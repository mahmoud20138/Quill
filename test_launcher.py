import io
import unittest
from unittest.mock import Mock, patch
from launch import Handler, SECRET

class BrowserDisconnect(unittest.TestCase):
    def test_no_second_response_on_aborted_browser_socket(self):
        for failure in (ConnectionAbortedError(10053,'aborted'),BrokenPipeError(),ConnectionResetError()):
            for on_header in (True,False):
                with self.subTest(error=failure,header=on_header):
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
                        opener.return_value.open.return_value.__enter__.return_value.read.return_value=b'{}'
                        h.handle_call()
                        send.assert_called_once_with(200)
                        self.assertTrue(h.close_connection)
                        self.assertEqual(h.wfile.write.call_count,1 if on_header else 2)

if __name__=='__main__':
    unittest.main()
