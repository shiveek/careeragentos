import asyncio
import argparse
import sys
from typing import Optional

from runner.app.auth import AuthManager
from runner.app.client import RunnerClient, RunnerClientError
from runner.app.config import RunnerConfig
from runner.app.task_worker import TaskWorker


async def cmd_enroll(api_url: str, enrollment_code: str):
    """Enroll runner using one-time code generated from Web Dashboard."""
    client = RunnerClient(api_url=api_url)
    try:
        data = await client.exchange_enrollment_code(enrollment_code)
        runner_id = data["runner_id"]
        token = data["runner_token"]
        name = data["name"]
        AuthManager.save_credentials(runner_id=runner_id, token=token, user_name=name)
        print(f"✅ Runner '{name}' successfully enrolled and connected!")
        print(f"   Runner ID: {runner_id}")
        print(f"   Scoped Token: {token[:12]}...")
    except RunnerClientError as e:
        print(f"❌ Enrollment failed: {e}")
        sys.exit(1)


async def cmd_login(api_url: str, user_token: str, runner_name: str, platform: str = "Windows-11"):
    """Register runner and save scoped token locally."""
    client = RunnerClient(api_url=api_url)
    try:
        data = await client.register_runner(
            user_token=user_token,
            name=runner_name,
            platform=platform,
            version="0.1.0",
        )
        runner_id = data["runner_id"]
        token = data["runner_token"]
        AuthManager.save_credentials(runner_id=runner_id, token=token, user_name=runner_name)
        print(f"✅ Runner '{runner_name}' successfully registered and authenticated!")
        print(f"   Runner ID: {runner_id}")
        print(f"   Scoped Token: {token[:12]}...")
    except RunnerClientError as e:
        print(f"❌ Login/Registration failed: {e}")
        sys.exit(1)


async def cmd_status(config: RunnerConfig):
    """Check status of registered runner."""
    runner_id, token, name = AuthManager.load_credentials()
    if not token or not runner_id:
        print("❌ No registered runner found. Run 'careeragent-runner enroll <code>' or 'login' first.")
        return

    client = RunnerClient(api_url=config.api_url, token=token)
    try:
        hb = await client.send_heartbeat(runner_id)
        print(f"CareerAgentOS Runner Status:")
        print(f"  Runner ID:          {runner_id}")
        print(f"  Name:               {name or 'Local Runner'}")
        print(f"  Status:             {hb.get('status', 'ONLINE')}")
        print(f"  Last Heartbeat:     {hb.get('last_seen_at')}")
        print(f"  API URL:            {config.api_url}")
        print(f"  Min Version:        {hb.get('minimum_supported_runner_version')}")
        print(f"  Recommended Ver:   {hb.get('recommended_runner_version')}")
    except RunnerClientError as e:
        print(f"❌ Unable to connect to CareerAgentOS Cloud API: {e}")


async def cmd_start(config: RunnerConfig):
    """Start local runner polling worker."""
    runner_id, token, _ = AuthManager.load_credentials()
    if not token or not runner_id:
        print("❌ No registered runner credentials found. Run 'careeragent-runner enroll' or 'login' first.")
        sys.exit(1)

    client = RunnerClient(api_url=config.api_url, token=token)
    worker = TaskWorker(config=config, client=client, runner_id=runner_id)
    try:
        await worker.start()
    except KeyboardInterrupt:
        print("\nStopping runner...")
        worker.stop()


def main():
    parser = argparse.ArgumentParser(description="CareerAgentOS Local Browser Runner CLI")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Enroll
    enroll_parser = subparsers.add_parser("enroll", help="Enroll runner using code from Web Dashboard")
    enroll_parser.add_argument("code", help="6-digit enrollment code from CareerAgentOS web application")
    enroll_parser.add_argument("--url", default="http://127.0.0.1:8000", help="CareerAgentOS API URL")

    # Login / Register
    login_parser = subparsers.add_parser("login", help="Register runner with candidate JWT token")
    login_parser.add_argument("--token", required=True, help="Candidate JWT access token")
    login_parser.add_argument("--name", default="My PC Runner", help="Name for this runner instance")
    login_parser.add_argument("--url", default="http://127.0.0.1:8000", help="CareerAgentOS API URL")

    # Status
    subparsers.add_parser("status", help="Check runner registration and connection status")

    # Start
    subparsers.add_parser("start", help="Start task worker polling loop")

    args = parser.parse_args()
    config = RunnerConfig.load()

    if args.command == "enroll":
        asyncio.run(cmd_enroll(api_url=args.url, enrollment_code=args.code))
    elif args.command == "login":
        asyncio.run(cmd_login(api_url=args.url, user_token=args.token, runner_name=args.name))
    elif args.command == "status":
        asyncio.run(cmd_status(config))
    elif args.command == "start":
        asyncio.run(cmd_start(config))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
