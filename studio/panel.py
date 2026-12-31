"""本地可视化项目面板：浏览、创建、打开各项目的沙盘与投影。

用法：python3 mc.py panel [--port 8765] [--no-open]
只监听 127.0.0.1，数据全部来自 projects/ 目录，不访问外网。
"""
import json
import mimetypes
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env  # noqa: E402
import projects as P  # noqa: E402

HERE = Path(__file__).resolve().parent
INDEX = HERE / 'panel' / 'index.html'
CONTENT_TYPES = {
    '.html': 'text/html; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.md': 'text/markdown; charset=utf-8',
    '.csv': 'text/csv; charset=utf-8',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.svg': 'image/svg+xml',
    '.litematic': 'application/octet-stream',
    '.gz': 'application/gzip',
}


class Handler(BaseHTTPRequestHandler):
    server_version = 'MCStudioPanel/1.0'

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body=b'', content_type='application/json; charset=utf-8', headers=None):
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _json(self, payload, code=200):
        self._send(code, json.dumps(payload, ensure_ascii=False).encode('utf-8'))

    def _project_dir(self, pid):
        raw = unquote(pid)
        if '/' in raw or '\\' in raw or raw in ('', '.', '..'):
            return None
        folder = P.PROJECTS / raw
        if (folder / 'project.json').is_file():
            return folder
        return None

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path in ('/', '/index.html'):
                self._send(200, INDEX.read_bytes(), 'text/html; charset=utf-8')
                return
            if path == '/api/env':
                status = env.status()
                status['python'] = sys.version.split()[0]
                status['projectCount'] = len(P.list_folders())
                self._json(status)
                return
            if path == '/api/projects':
                self._json([P.summary(folder) for folder in P.list_folders()])
                return
            if path.startswith('/api/project/'):
                folder = self._project_dir(path[len('/api/project/'):])
                if not folder:
                    self._json({'error': '项目不存在'}, 404)
                    return
                self._json(P.summary(folder))
                return
            if path.startswith('/files/'):
                rest = path[len('/files/'):]
                parts = rest.split('/', 1)
                if len(parts) != 2:
                    self._json({'error': '路径无效'}, 404)
                    return
                folder = self._project_dir(parts[0])
                if not folder:
                    self._json({'error': '项目不存在'}, 404)
                    return
                target = (folder / unquote(parts[1])).resolve()
                if folder.resolve() not in target.parents or not target.is_file():
                    self._json({'error': '文件不存在'}, 404)
                    return
                suffix = target.suffix.lower()
                content_type = CONTENT_TYPES.get(suffix) or mimetypes.guess_type(target.name)[0] or 'application/octet-stream'
                headers = {}
                if suffix == '.litematic':
                    headers['Content-Disposition'] = f'attachment; filename="{target.name.encode("utf-8").decode("latin-1", "ignore")}"; filename*=UTF-8\'\'{target.name}'
                self._send(200, target.read_bytes(), content_type, headers)
                return
            self._json({'error': '未找到'}, 404)
        except BrokenPipeError:
            pass
        except Exception as exc:  # noqa: BLE001
            self._json({'error': str(exc)}, 500)

    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get('Content-Length') or 0)
        if length > 1_000_000:
            self._json({'error': '请求过大'}, 413)
            return
        try:
            body = json.loads(self.rfile.read(length) or b'{}')
        except ValueError:
            self._json({'error': 'JSON 格式错误'}, 400)
            return
        try:
            if parsed.path == '/api/create':
                name = str(body.get('name', '')).strip()
                mode = body.get('mode', 'new')
                seed = body.get('seed')
                version = body.get('version') or env.VERSION
                dimension = body.get('dimension', 'overworld')
                world = (body.get('world') or '').strip() or None
                coords = None
                if body.get('centerX') not in (None, '') and body.get('centerZ') not in (None, ''):
                    coords = [int(body['centerX']), int(body['centerZ'])]
                ident = (body.get('id') or '').strip() or None
                folder = P.create(name, version=version, seed=seed, mode=mode, dimension=dimension,
                                  world=world, coords=coords, ident=ident)
                self._json(P.summary(folder), 201)
                return
            if parsed.path == '/api/stage':
                folder = self._project_dir(body.get('id', ''))
                if not folder:
                    self._json({'error': '项目不存在'}, 404)
                    return
                project = P.load(folder)
                P.set_stage(project, body.get('stage', ''))
                P.save(project, folder)
                P.write_readme(folder, project)
                self._json(P.summary(folder))
                return
            self._json({'error': '未找到'}, 404)
        except (ValueError, FileExistsError, KeyError, TypeError) as exc:
            self._json({'error': str(exc)}, 400)


def serve(port=8765, open_browser=True):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    url = f'http://127.0.0.1:{port}/'
    print(f'项目面板已启动：{url}  （Ctrl+C 退出）')
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n面板已关闭')
    finally:
        server.server_close()


if __name__ == '__main__':
    serve()
