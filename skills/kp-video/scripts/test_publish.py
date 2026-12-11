#!/usr/bin/env python3
"""Local tests of publish.py against a fake Buffer and SmmBox: python skills/kp-video/scripts/test_publish.py."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buffer_api  # noqa: E402
import connect  # noqa: E402

SCRIPT = Path(__file__).with_name('publish.py')


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, body, code=200, headers=None):
        raw = json.dumps(body).encode()
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, str(v))
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(raw)

    # ----- SmmBox -----
    def smmbox(self, method, raw=b''):
        st = self.server.state
        if self.headers.get('Authorization') != 'Bearer smm-key':
            self.send_json({'success': False, 'error': {'code': 'auth', 'message': 'bad token'}}, 401)
            return
        path = urllib.parse.urlsplit(self.path)
        q = urllib.parse.parse_qs(path.query)
        if method == 'GET' and path.path == '/smmbox/groups':
            groups = [{'id': 101, 'social': 'io', 'type': 'user', 'name': 'Brand IG'},
                      {'id': 102, 'social': 'io', 'type': 'user', 'name': 'Second IG'},
                      {'id': 201, 'social': 'gg', 'type': 'user', 'name': 'Brand YT'},
                      {'id': 301, 'social': 'to', 'type': 'user', 'name': 'Brand TT'},
                      {'id': 401, 'social': 'vk', 'type': 'group', 'name': 'VK'}]
            self.send_json({'success': True, 'response': groups})
        elif method == 'POST' and path.path == '/smmbox/upload':
            assert q.get('type') == ['video']
            assert b'filename="video.mp4"' in raw and b'test-video' in raw
            st['smm_uploads'] += 1
            self.send_json({'success': True, 'response': {'url': 'https://cdn.test/v.mp4', 'width': 1080,
                                                          'height': 1920, 'duration': 15.0, 'size': 18, 'ext': 'mp4'}})
        elif method == 'POST' and path.path == '/smmbox/posts/postpone':
            body = json.loads(raw)
            post = body['posts'][0]
            st['smm_posts'].append(post)
            pid = 9000 + len(st['smm_posts'])
            if str(post['group']['id']) == st.get('smm_fail_group'):
                self.send_json({'success': False, 'error': {'code': 'x', 'message': 'mock group error'}})
                return
            self.send_json({'success': True, 'response': {'posts': [{**post, 'id': pid}],
                                                          'links': [f'https://smmbox.com/p/{pid}']}})
        elif method == 'GET' and path.path == '/smmbox/posts':
            status = q['status'][0]
            ids = [9000 + i + 1 for i in range(len(st['smm_posts']))] if status == 'published' else []
            self.send_json({'success': True, 'response': [{'id': i} for i in ids]})
        else:
            self.send_json({'success': False, 'error': {'code': '404', 'message': 'unexpected'}}, 404)

    def do_GET(self):
        if self.path.startswith('/smmbox'):
            self.smmbox('GET')
        else:
            self.send_json({}, 404)

    # ----- Buffer -----
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        if self.path.startswith('/smmbox'):
            self.smmbox('POST', raw)
            return
        state = self.server.state
        if self.path.startswith('/buffer-uploads/uploads'):
            state['uploads'] += 1
            state['offset'] = len(raw)
            self.send_json({}, 201, {'Location': '/buffer-uploads/uploads/upload1', 'Upload-Offset': len(raw)})
            return
        if self.headers.get('Authorization') == 'Bearer rate-test-key':
            self.send_json({}, 429, {'Retry-After': '17'})
            return
        if self.headers.get('Authorization') == 'Bearer invalid-test-key':
            self.send_json({}, 401)
            return
        req = json.loads(raw)
        query, variables = req['query'], req.get('variables') or {}
        if 'createPost' in query:
            inp = variables.get('input') or {}
            state['creates'].append(inp)
            if inp.get('channelId') == state['fail_channel']:
                self.send_json({'data': {'createPost': {'message': 'mock channel error'}}})
            else:
                self.send_json({'data': {'createPost': {'post': {'id': 'post-' + inp['channelId'], 'text': inp.get('text')}}}})
        elif 'organizations' in query:
            self.send_json({'data': {'account': {'organizations': [{'id': 'org1'}]}}})
        elif 'channels' in query:
            channels = [{'id': 'ig1', 'service': 'instagram', 'type': 'profile', 'name': 'Personal Instagram'},
                        {'id': 'yt1', 'service': 'youtube', 'type': 'channel', 'name': 'Channel YouTube'},
                        {'id': 'tt1', 'service': 'tiktok', 'type': 'profile', 'name': 'TikTok'}]
            if state.get('youtube_only'):
                channels = channels[1:2]
            self.send_json({'data': {'channels': channels}})
        elif 'assets' in query:
            state['polls'] = state.get('polls', 0) + 1
            self.send_json({'data': {'assets': {'edges': [{'node': {'id': 'asset1', 'status': 'ready'}}]}}})
        elif 'post(' in query:
            self.send_json({'data': {'post': {'id': 'post1', 'status': 'sent', 'externalLink': 'https://example.test/post1'}}})
        else:
            self.send_json({'errors': [{'message': 'unexpected query'}]})

    def do_PATCH(self):
        state = self.server.state
        raw = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        assert int(self.headers['Upload-Offset']) == state['offset']
        state['offset'] += len(raw)
        state['patches'] += 1
        self.send_json({'id': 'asset1', 'status': state.get('upload_status', 'ready')}, 200, {'Upload-Offset': state['offset']})


class Base(unittest.TestCase):
    keys = {}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='kp-publish-')
        self.folder = Path(self.tmp.name) / 'Ролик with spaces'
        (self.folder / 'publish').mkdir(parents=True)
        (self.folder / 'видео.mp4').write_bytes(b'\0\0\0\x08moov' + b'test-video')  # moov first, no ffmpeg needed
        self.post = {'file': 'видео.mp4', 'youtube': {'title': 'Тест #shorts', 'description': 'Текст'},
                     'instagram': {'caption': 'Текст'}, 'tiktok': {'caption': 'Текст'}}
        self.save_post()
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.srv.state = {'uploads': 0, 'patches': 0, 'offset': 0, 'creates': [], 'fail_channel': None,
                          'smm_uploads': 0, 'smm_posts': []}
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(('BUFFER_', 'SMMBOX_', 'KP_'))}
        self.env.update(KP_HOME=str(Path(self.tmp.name) / 'home'), PYTHONIOENCODING='utf-8',
                        KP_PUBLISH_BASE=f'http://127.0.0.1:{self.srv.server_port}', **self.keys)

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def save_post(self):
        (self.folder / 'publish/post.json').write_text(json.dumps(self.post, ensure_ascii=False), encoding='utf-8')

    def cli(self, *args, expected=0):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], env=self.env, cwd=self.tmp.name,
                           capture_output=True, text=True, encoding='utf-8', timeout=30)
        self.assertEqual(r.returncode, expected, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def run_post(self, *args, expected=0):
        return self.cli('post', '--folder', str(self.folder), *args, expected=expected)

    def log(self):
        return json.loads((self.folder / 'publish/log.json').read_text(encoding='utf-8'))


class BufferFlow(Base):
    keys = {'BUFFER_API_KEY': 'mock-key'}

    def test_whole_flow(self):
        status = self.cli('status')
        self.assertIn('ig1', status)
        self.assertIn('yt1', status)
        preview = self.run_post()
        self.assertIn('Buffer', preview)
        self.assertIn('напоминание', preview)
        self.assertEqual(self.srv.state['uploads'], 0)
        self.run_post('--go')
        self.assertEqual(self.srv.state['uploads'], 1)
        creates = self.srv.state['creates']
        self.assertEqual(len(creates), 3)
        ig = next(c for c in creates if c['channelId'] == 'ig1')
        self.assertEqual(ig['schedulingType'], 'notification')
        self.assertEqual(ig['metadata']['instagram']['type'], 'reel')
        self.run_post('--go')
        self.assertEqual(len(creates), 3)  # log blocks duplicates
        self.assertIn('https://example.test/post1', self.cli('check', '--folder', str(self.folder)))
        self.assertTrue(all(e['status'] == 'published' for e in self.log()))
        self.run_post('--go', '--again')
        self.assertEqual(len(creates), 6)

    def test_missing_channels(self):
        self.srv.state['youtube_only'] = True
        status = self.cli('status')
        self.assertIn('Instagram Reels: не подключён — https://publish.buffer.com', status)
        self.run_post(expected=2)
        self.assertEqual(self.srv.state['creates'], [])

    def test_channel_failure_does_not_stop_others(self):
        self.srv.state['fail_channel'] = 'yt1'
        self.run_post('--go', expected=5)
        log = self.log()
        self.assertEqual(next(e for e in log if e['platform'] == 'youtube')['status'], 'failed')
        self.assertTrue(all(e['status'] != 'failed' for e in log if e['platform'] != 'youtube'))
        self.assertEqual(self.srv.state['uploads'], 1)

    def test_rate_limit_message(self):
        with patch.dict(os.environ, self.env):
            with self.assertRaises(buffer_api.BufferError) as error:
                buffer_api.BufferClient('rate-test-key').channels()
        self.assertIn('429', str(error.exception))

    def test_connect_recognizes_401(self):
        real = urllib.request.urlopen

        def local(req, **kw):
            req.full_url = self.env['KP_PUBLISH_BASE'] + '/buffer'
            return real(req, **kw)

        with patch.object(connect.urllib.request, 'urlopen', side_effect=local):
            ok, message = connect.check('BUFFER_API_KEY', 'invalid-test-key')
        self.assertFalse(ok)
        self.assertIn('401', message)
        self.assertNotIn('invalid-test-key', message)


class SmmboxFlow(Base):
    keys = {'SMMBOX_API_KEY': 'smm-key', 'BUFFER_API_KEY': 'mock-key'}

    def test_default_is_smmbox_and_needs_channel_when_several(self):
        preview = self.run_post(expected=2)
        self.assertIn('SmmBox', preview)
        self.assertIn('instagram.channel', preview)
        self.assertEqual(self.srv.state['smm_posts'], [])

    def test_whole_flow(self):
        self.post['instagram']['channel'] = '102'
        self.save_post()
        status = self.cli('status')
        self.assertIn('Second IG — id 102', status)
        self.assertNotIn('VK', status)
        self.run_post()
        self.assertEqual(self.srv.state['smm_uploads'], 0)
        self.run_post('--go')
        self.assertEqual(self.srv.state['smm_uploads'], 1)  # one upload for all platforms
        posts = {p['group']['social']: p for p in self.srv.state['smm_posts']}
        self.assertEqual(set(posts), {'io', 'gg', 'to'})
        self.assertEqual(str(posts['io']['group']['id']), '102')
        self.assertIn('reels', posts['io']['options'])
        video = lambda p: next(a for a in p['attachments'] if a['type'] == 'video')
        self.assertEqual(video(posts['to'])['tt_privacy'], 'PUBLIC_TO_EVERYONE')
        self.assertEqual(video(posts['gg'])['title'], 'Тест #shorts')
        self.assertEqual(video(posts['gg'])['yt_privacy'], 'public')
        self.assertEqual(video(posts['io'])['url'], 'https://cdn.test/v.mp4')
        self.run_post('--go')
        self.assertEqual(len(self.srv.state['smm_posts']), 3)
        self.cli('check', '--folder', str(self.folder))
        self.assertTrue(all(e['status'] == 'published' and e['via'] == 'smmbox' for e in self.log()))

    def test_service_override_to_buffer(self):
        self.post['service'] = 'buffer'
        self.save_post()
        self.run_post('--go')
        self.assertEqual(len(self.srv.state['creates']), 3)
        self.assertEqual(self.srv.state['smm_posts'], [])

    def test_failure_of_one_group(self):
        self.post['instagram']['channel'] = '101'
        self.save_post()
        self.srv.state['smm_fail_group'] = '301'
        self.run_post('--go', expected=5)
        log = self.log()
        self.assertEqual(next(e for e in log if e['platform'] == 'tiktok')['status'], 'failed')
        self.assertIn('mock group error', next(e for e in log if e['platform'] == 'tiktok')['error'])

    def test_bad_key(self):
        self.env['SMMBOX_API_KEY'] = 'wrong'
        out = self.cli('status', expected=2)
        self.assertIn('401', out)
        self.assertNotIn('wrong', out.replace('wrong-', ''))


class NoService(Base):
    def test_nothing_connected(self):
        self.assertIn('connect.py', self.cli('status', expected=2))
        self.assertIn('BUFFER_API_KEY', self.run_post(expected=2))


if __name__ == '__main__':
    unittest.main(verbosity=2)
