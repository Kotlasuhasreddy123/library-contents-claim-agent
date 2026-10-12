"""Evidence download stays valid without holding the complete ZIP in RAM."""
import asyncio
import concurrent.futures
import json
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

from fastapi.responses import FileResponse

import server
from claim.domain import blank_packet


class ArchiveTests(unittest.TestCase):
    def test_concurrent_saves_leave_a_complete_packet(self):
        with tempfile.TemporaryDirectory(dir=server.ROOT) as root:
            self.assertTrue(Path(root).resolve().is_relative_to(server.ROOT.resolve()))
            state = SimpleNamespace(path=Path(root),packet=blank_packet('a'*32,'US','USD','test'),
                save_lock=threading.RLock())
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(lambda _: server.Session.save(state),range(12)))
            saved = json.loads((state.path/'claim_packet.json').read_text(encoding='utf-8'))
            self.assertEqual(saved['sweep']['id'],'a'*32)
            self.assertFalse(list(state.path.glob('packet.*.tmp')))

    def test_download_creates_valid_temporary_archive_and_removes_it(self):
        original_data = server.DATA
        with tempfile.TemporaryDirectory(dir=server.ROOT) as root:
            self.assertTrue(Path(root).resolve().is_relative_to(server.ROOT.resolve()))
            server.DATA = Path(root)
            try:
                sid = 'a' * 32
                sweep = server.DATA / sid
                (sweep / 'frames').mkdir(parents=True)
                (sweep / 'claim_packet.json').write_text('{"status":"test"}', encoding='utf-8')
                (sweep / 'frames' / 'f000001.jpg').write_bytes(b'example frame')

                response = server.download(sid)
                self.assertIsInstance(response, FileResponse)
                archive = Path(response.path)
                self.assertTrue(archive.is_file())
                with zipfile.ZipFile(archive) as zipped:
                    self.assertEqual(zipped.read('claim_packet.json'), b'{"status":"test"}')
                    self.assertEqual(zipped.read('frames/f000001.jpg'), b'example frame')

                asyncio.run(response.background())
                self.assertFalse(archive.exists())
            finally:
                server.DATA = original_data
