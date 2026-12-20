"""CloudFlow desktop launcher. Double-click START_CLOUDFLOW.bat (or the built CloudFlow.exe):
starts the Flask backend in a background thread, waits until it answers, then opens a native window on the login screen.
   python app.py            -> desktop window (needs pywebview; falls back to the default browser if it is missing)
   python app.py --check    -> start backend, verify it answers, exit (used for testing / packaging)"""
import os, sys, socket, threading, time, traceback, urllib.request, webbrowser

def log_path():
    import store; return os.path.join(store.data_dir(), 'cloudflow.log')

def fatal(title, text):
    try:
        with open(log_path(), 'a', encoding='utf-8') as f: f.write(f'{time.ctime()} {title}: {text}\n')
    except Exception: pass
    print(f'[{title}] {text}', file=sys.stderr)
    if os.name == 'nt':
        try:
            import ctypes; ctypes.windll.user32.MessageBoxW(0, f'{text}\n\nDetails are in: {log_path()}', f'CloudFlow - {title}', 0x10)
        except Exception: pass

def free_port(pref=8765):
    for p in (pref, 0):
        s = socket.socket(); 
        try: s.bind(('127.0.0.1', p)); port = s.getsockname()[1]; s.close(); return port
        except OSError: s.close()
    raise RuntimeError('No free local port available.')

def main():
    try:
        import server, engine            # importing loads your DQN modules; failures surface here with a clear message
        engine.get_q()                   # load the DQN checkpoint now so problems show at startup, not at first run
    except Exception as e:
        fatal('Startup failed', f'Could not load the scheduling engine or DQN checkpoint:\n{e}\n\n{traceback.format_exc()[-600:]}'); return 1
    port = free_port(); url = f'http://127.0.0.1:{port}/'
    threading.Thread(target=server.run_server, args=(port,), daemon=True).start()
    for _ in range(100):
        try:
            if urllib.request.urlopen(url + 'api/health', timeout=1).status == 200: break
        except Exception: time.sleep(0.1)
    else:
        fatal('Backend did not start', 'The background scheduler service did not respond within 10 seconds.'); return 1
    if '--check' in sys.argv: print('BACKEND OK', url); return 0
    try:
        import webview
        webview.create_window('CloudFlow - Adaptive Cloud Task Scheduler', url, width=1366, height=820, min_size=(1100, 700))
        webview.start()
    except Exception as e:             # no pywebview / WebView2: open the same UI in the default browser instead
        print('Desktop window unavailable (', e, ') - opening in your browser. Close this window to quit.')
        webbrowser.open(url)
        try:
            while True: time.sleep(1)
        except KeyboardInterrupt: pass
    return 0

if __name__ == '__main__':
    sys.exit(main())
