import io
import os
import unittest
from unittest.mock import Mock, patch
from launch import Handler, SECRET

class DefaultLocalKey(unittest.TestCase):
    @patch.dict(os.environ, {'QUILL_LOCAL_API_KEY':'dummy-launcher-only'})
    def test_default_used_only_for_exact_local_address(self):
        local='http://localhost:20128/v1'
        for base,path,typed,expected in [
            (local,'/api/models',None,'Bearer dummy-launcher-only'),
            (local,'/api/chat/completions',None,'Bearer dummy-launcher-only'),
            (local,'/api/chat/completions','Bearer override','Bearer override'),
            (local,'/api/detect',None,None),
            (local,'/api/detect','Bearer detector','Bearer detector'),
            ('http://localhost:20129/v1','/api/models',None,None),
            ('http://127.0.0.1:20128/v1','/api/models',None,None),
            ('https://api.openai.com/v1','/api/chat/completions',None,None)
        ]:
            with self.subTest(base=base,path=path,typed=typed):
                h=Handler.__new__(Handler)
                h.server=Mock(server_port=49393)
                h.command='GET' if path.endswith('models') else 'POST'
                h.path=path
                h.headers={'Host':'127.0.0.1:49393','X-Quill-Bridge':SECRET,
                           'X-Quill-Base':base,'Content-Length':'2'}
                if typed:
                    h.headers['Authorization']=typed
                h.rfile=io.BytesIO(b'{}')
                with patch('launch.build_opener') as opener,patch.object(h,'reply') as reply:
                    response=opener.return_value.open.return_value.__enter__.return_value
                    response.read.return_value=b'{}'
                    h.handle_call()
                    req=opener.return_value.open.call_args.args[0]
                    assert req.get_header('Authorization')==expected
                    reply.assert_called_once_with(200,b'{}')

    @patch.dict(os.environ, {'QUILL_LOCAL_API_KEY':'dummy-launcher-only'})
    def test_launcher_page_never_embeds_key(self):
        h=Handler.__new__(Handler)
        h.server=Mock(server_port=49393)
        h.command='GET'
        h.path='/'
        h.headers={'Host':'127.0.0.1:49393'}
        with patch.object(h,'reply') as reply:
            h.handle_call()
            page=reply.call_args.args[1]
            self.assertIn(b'quill-local-key-base',page)
            self.assertNotIn(b'dummy-launcher-only',page)


class BrowserDisconnect(unittest.TestCase):
    def test_no_second_response_on_aborted_browser_socket(self):
        for failure in (ConnectionAbortedError(10053,'aborted'),BrokenPipeError(),ConnectionResetError()):
            for on_header,stream in ((True,False),(False,False),(True,True),(False,True)):
                with self.subTest(error=failure,header=on_header,stream=stream):
                    h=Handler.__new__(Handler)
                    h.server=Mock(server_port=49393)
                    h.request_version='HTTP/1.1'
                    h.command='POST'
                    h.requestline='POST /api/chat/completions HTTP/1.1'
                    h.path='/api/chat/completions'
                    h.headers={'Host':'127.0.0.1:49393','X-Quill-Base':'http://127.0.0.1:1234/v1',
                               'X-Quill-Bridge':SECRET,'Content-Length':'2'}
                    h.rfile=io.BytesIO(b'{}')
                    h.wfile=Mock()
                    h.wfile.write.side_effect=[failure] if on_header else [1,failure]
                    with patch('launch.build_opener') as opener,patch.object(h,'send_response',wraps=h.send_response) as send:
                        response=opener.return_value.open.return_value.__enter__.return_value
                        response.headers.get_content_type.return_value='text/event-stream' if stream else 'application/json'
                        response.read1.side_effect=[b'data: [DONE]\n\n',b'']
                        response.read.return_value=b'{}'
                        h.handle_call()
                        send.assert_called_once_with(200)
                        self.assertTrue(h.close_connection)
                        self.assertEqual(h.wfile.write.call_count,1 if on_header else 2)

if __name__=='__main__':
    unittest.main()
