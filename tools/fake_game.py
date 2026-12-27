"""A stand-in for the game's telemetry server, for testing live telemetry without Star Citizen.

    python tools/fake_game.py --passphrase test123      (listens on 127.0.0.1:2942)

Start a test copy of the app with HANGAR_LEDGER_TELEMETRY=127.0.0.1:<port> and that passphrase. It streams the simulator's frames
through real gRPC with the same auth rule as the game (Bearer passphrase).
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import grpc  # noqa: E402

from simulator import HZ, Simulator  # noqa: E402 - this also puts the telemetry bindings on the path
from sc.game.telemetry.v1 import api_pb2, api_pb2_grpc  # noqa: E402


class FakeTelemetry(api_pb2_grpc.GameTelemetryServiceServicer):
    def __init__(self, passphrase: str) -> None:
        self.passphrase = passphrase

    async def TelemetryStream(self, request, context):
        auth = dict(context.invocation_metadata()).get("authorization", "")
        if auth != f"Bearer {self.passphrase}":
            await context.abort(grpc.StatusCode.UNAUTHENTICATED, "bad passphrase")
        sim = Simulator(("Drake Cutlass Black", "DRAK_Cutlass_Black", "Drake Interplanetary"))
        while True:
            yield sim.message()
            await asyncio.sleep(1 / HZ)

    async def TriggerGameAction(self, request, context):
        await context.abort(grpc.StatusCode.UNIMPLEMENTED, "not part of the fake")

    async def ListTriggerableActions(self, request, context):
        return api_pb2.ListTriggerableActionsResponse()


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=2942)
    ap.add_argument("--passphrase", default="test123")
    args = ap.parse_args()
    server = grpc.aio.server()
    api_pb2_grpc.add_GameTelemetryServiceServicer_to_server(FakeTelemetry(args.passphrase), server)
    server.add_insecure_port(f"127.0.0.1:{args.port}")
    await server.start()
    print(f"Fake game telemetry on 127.0.0.1:{args.port} (passphrase {args.passphrase}). Ctrl+C to stop.")
    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(main())
