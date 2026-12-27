import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:webview_flutter/webview_flutter.dart';
void main() => runApp(const MaterialApp(debugShowCheckedModeBanner: false, home: Website()));
class Website extends StatefulWidget {
  const Website({super.key});
  @override State<Website> createState() => _WebsiteState();
}
class _WebsiteState extends State<Website> {
  late final WebViewController controller;
  int progress = 0;
  String? error;
  @override void initState() {
    super.initState();
    controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setNavigationDelegate(NavigationDelegate(
        onProgress: (p) { if (mounted) setState(() => progress = p); },
        onPageStarted: (_) { if (mounted) setState(() => error = null); },
        onWebResourceError: (e) { if (e.isForMainFrame == true && mounted) setState(() => error = e.description); },
        onNavigationRequest: (r) => ['https', 'http', 'about'].contains(Uri.tryParse(r.url)?.scheme) ? NavigationDecision.navigate : NavigationDecision.prevent,
      ))
      ..loadRequest(Uri.parse(__WEB_URL__));
  }
  @override Widget build(BuildContext context) => PopScope(
    canPop: false,
    onPopInvokedWithResult: (didPop, result) async {
      if (didPop) return;
      if (await controller.canGoBack()) { await controller.goBack(); }
      else { await SystemNavigator.pop(); }
    },
    child: Scaffold(body: SafeArea(child: Column(children: [
      if (progress < 100) LinearProgressIndicator(value: progress / 100),
      if (error != null) MaterialBanner(content: Text(error!), actions: [TextButton(onPressed: () => controller.reload(), child: const Text('Coba lagi'))]),
      Expanded(child: WebViewWidget(controller: controller)),
    ]))),
  );
}
