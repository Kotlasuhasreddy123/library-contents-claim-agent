import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from claim.vision import generate_with_retry


class ProviderError(Exception):
    def __init__(self, code):
        super().__init__(str(code))
        self.code = code


class RetryTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_transient_failure_is_retried(self):
        call = AsyncMock(side_effect=[ProviderError(503), 'response'])
        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=call)))
        with patch('claim.vision.asyncio.sleep', new_callable=AsyncMock):
            self.assertEqual(await generate_with_retry(client, model='test'), 'response')
        self.assertEqual(call.await_count, 2)

    async def test_quota_error_is_not_retried(self):
        call = AsyncMock(side_effect=ProviderError(429))
        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=call)))
        with self.assertRaises(ProviderError):
            await generate_with_retry(client, model='test')
        self.assertEqual(call.await_count, 1)
