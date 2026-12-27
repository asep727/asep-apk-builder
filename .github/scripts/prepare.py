import hashlib, json, os, pathlib, shutil, subprocess, sys, zipfile, stat

mode = sys.argv[1]
if mode == 'flutter':
    root = pathlib.Path('source').resolve()
    root.mkdir(exist_ok=True)
    with zipfile.ZipFile('input.zip') as z:
        if len(z.infolist()) > 50000 or sum(x.file_size for x in z.infolist()) > 2 * 1024**3:
            raise ValueError('ZIP terlalu besar setelah diekstrak (maks 2 GB / 50 ribu file).')
        for item in z.infolist():
            if any(ord(c) < 32 for c in item.filename):
                raise ValueError('Nama file ZIP mengandung karakter kontrol.')
            target = (root / item.filename).resolve()
            if not target.is_relative_to(root) or stat.S_ISLNK(item.external_attr >> 16):
                raise ValueError('ZIP berisi path atau symlink yang tidak aman.')
        z.extractall(root)
    candidates = [p for p in root.rglob('pubspec.yaml') if not any(x in p.parts for x in ['.dart_tool', 'build', '.git', '__MACOSX'])]
    if not candidates:
        raise ValueError('pubspec.yaml tidak ditemukan. Kirim source Flutter, bukan APK.')
    level = min(len(p.parts) for p in candidates)
    candidates = [p for p in candidates if len(p.parts) == level]
    if len(candidates) != 1:
        raise ValueError('ZIP berisi beberapa project. Kirim satu project Flutter per ZIP.')
    project = candidates[0].parent
    if not (project / 'android').is_dir():
        raise ValueError('Folder android tidak ditemukan di source Flutter.')
    with open(os.environ['GITHUB_ENV'], 'a') as out:
        out.write('PROJECT_DIR=' + str(project) + '\n')
else:
    url, name = os.environ['WEB_URL'], os.environ['APP_NAME'].strip()
    from urllib.parse import urlparse
    if urlparse(url).scheme not in ('http', 'https') or not name or len(name) > 80:
        raise ValueError('URL atau nama aplikasi tidak valid.')
    # Separate package per website, stable across builds for the same URL.
    package = 'webapp_' + hashlib.sha256(url.encode()).hexdigest()[:12]
    subprocess.run(['flutter', 'create', '--platforms=android', '--org', 'com.asep', '--project-name', package, 'webapp'], check=True)
    subprocess.run(['flutter', 'pub', 'add', 'webview_flutter:^4.10.0'], cwd='webapp', check=True)
    subprocess.run(['flutter', 'pub', 'add', '--dev', 'flutter_launcher_icons:^0.14.3'], cwd='webapp', check=True)
    from PIL import Image
    dest = pathlib.Path('webapp/assets')
    dest.mkdir(exist_ok=True)
    Image.open('icon.png').convert('RGBA').resize((1024, 1024)).save(dest/'icon.png')
    with open('webapp/pubspec.yaml', 'a') as out:
        out.write('\nflutter_launcher_icons:\n  android: true\n  ios: false\n  image_path: assets/icon.png\n  min_sdk_android: 21\n')
    # JSON strings are valid Dart string literals after escaping interpolation ($).
    quoted_url = json.dumps(url).replace('$', '\\$')
    dart = pathlib.Path('.github/scripts/webview.dart').read_text().replace('__WEB_URL__', quoted_url)
    pathlib.Path('webapp/lib/main.dart').write_text(dart)
    import xml.etree.ElementTree as ET
    ET.register_namespace('android', 'http://schemas.android.com/apk/res/android')
    ns = '{http://schemas.android.com/apk/res/android}'
    manifest = pathlib.Path('webapp/android/app/src/main/AndroidManifest.xml')
    tree = ET.parse(manifest)
    ET.SubElement(tree.getroot(), 'uses-permission', {ns+'name': 'android.permission.INTERNET'})
    app = tree.getroot().find('application')
    app.set(ns+'label', name)
    if urlparse(url).scheme == 'http':
        app.set(ns+'usesCleartextTraffic', 'true')
    tree.write(manifest, encoding='utf-8', xml_declaration=True)
    subprocess.run(['dart', 'run', 'flutter_launcher_icons'], cwd='webapp', check=True)
    with open(os.environ['GITHUB_ENV'], 'a') as out:
        out.write('PROJECT_DIR=' + str(pathlib.Path('webapp').resolve()) + '\n')
