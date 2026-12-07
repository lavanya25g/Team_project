"""Week 4 regression tests for serialization, remote execution, and results."""

import asyncio
import unittest
from unittest.mock import patch

from execution.remote_task import (
    RemoteTaskError,
    RemoteTaskProtocolError,
    submit_task,
)
from execution.task_codec import (
    decode_result,
    encode_result,
    encode_task,
    sign_payload,
)
from execution.task_handler import handle_task_message
from execution.task_results import TaskResultTracker
from execution.task_udp_server import UDPTaskServer


SECRET = "meshweaver-week4-test-secret"


def add(a, b):
    return a + b


def fail_with_value_error():
    raise ValueError("week4 execution failure")


class TestWeek4CodecAndAuthentication(unittest.TestCase):
    def test_complex_result_round_trip(self):
        original = {
            "numbers": (1, 2, 3),
            "labels": {"alpha", "beta"},
            "raw": b"meshweaver",
        }
        restored = decode_result(encode_result(original))
        self.assertEqual(restored, original)

    def test_invalid_signature_is_rejected_before_deserialization(self):
        payload = {
            "task_id": "week4-tampered-task",
            "task_data": encode_task(add, (10, 20), {}),
        }
        payload["signature"] = sign_payload(payload, SECRET)
        payload["task_data"] = "tampered-after-signing"
        message = {
            "message_id": "week4-message",
            "sender_id": "peer-a",
            "message_type": "TASK_SUBMIT",
            "payload": payload,
        }

        with patch("execution.task_handler.decode_task") as decode_mock:
            response = handle_task_message(message, SECRET)

        self.assertEqual(response["message_type"], "TASK_ERROR")
        self.assertEqual(response["payload"]["error_type"], "PermissionError")
        decode_mock.assert_not_called()


class TestWeek4RemoteResponseValidation(unittest.IsolatedAsyncioTestCase):
    async def test_wrong_task_id_is_rejected(self):
        async def fake_send_message(**_kwargs):
            return {
                "message_type": "TASK_RESULT",
                "payload": {
                    "task_id": "not-the-request-task",
                    "status": "SUCCESS",
                    "result_data": encode_result(30),
                },
            }

        with self.assertRaises(RemoteTaskProtocolError):
            await submit_task(
                "127.0.0.1", 9998, "peer-a", add,
                args=(10, 20), shared_secret=SECRET,
                send_message_func=fake_send_message,
            )

    async def test_tampered_result_signature_is_rejected(self):
        async def fake_send_message(**message_args):
            request_message = {
                "message_id": "week4-request",
                "sender_id": message_args["sender_id"],
                "message_type": message_args["message_type"],
                "payload": message_args["payload"],
            }
            response = handle_task_message(request_message, SECRET)
            response["payload"]["result_data"] = encode_result(999)
            return response

        with self.assertRaises(RemoteTaskProtocolError):
            await submit_task(
                "127.0.0.1", 9998, "peer-a", add,
                args=(10, 20), shared_secret=SECRET,
                send_message_func=fake_send_message,
            )

    async def test_unexpected_response_type_is_rejected(self):
        async def fake_send_message(**_kwargs):
            return {"message_type": "ERROR", "payload": {}}

        with self.assertRaises(RemoteTaskProtocolError):
            await submit_task(
                "127.0.0.1", 9998, "peer-a", add,
                args=(1, 2), shared_secret=SECRET,
                send_message_func=fake_send_message,
            )

    async def test_missing_response_is_reported_as_timeout(self):
        async def fake_send_message(**_kwargs):
            return None

        with self.assertRaises(TimeoutError):
            await submit_task(
                "127.0.0.1", 9998, "peer-a", add,
                args=(1, 2), shared_secret=SECRET,
                send_message_func=fake_send_message,
            )


class TestWeek4RealUDPFailurePath(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        loop = asyncio.get_running_loop()
        self.tracker = TaskResultTracker()
        self.transport, self.protocol = await loop.create_datagram_endpoint(
            lambda: UDPTaskServer(
                SECRET,
                receiver_id="peer-worker",
                result_tracker=self.tracker,
            ),
            local_addr=("127.0.0.1", 0),
        )
        self.host, self.port = self.transport.get_extra_info("sockname")[:2]

    async def asyncTearDown(self):
        self.transport.close()
        await asyncio.sleep(0)

    async def test_remote_execution_failure_returns_error_and_tracks_failed(self):
        with self.assertRaises(RemoteTaskError) as raised:
            await submit_task(
                peer_host=self.host,
                peer_port=self.port,
                sender_id="peer-client",
                function=fail_with_value_error,
                shared_secret=SECRET,
            )

        error = raised.exception
        self.assertEqual(error.error_type, "ValueError")
        self.assertEqual(error.error_message, "week4 execution failure")
        self.assertEqual(
            self.tracker.get(error.task_id)["status"],
            "FAILED",
        )
        self.assertEqual(
            self.tracker.get(error.task_id)["error_type"],
            "ValueError",
        )


if __name__ == "__main__":
    unittest.main()
