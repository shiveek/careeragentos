import asyncio
import logging
from typing import Optional

from runner.app.browser import BrowserManager
from runner.app.client import RunnerClient, RunnerClientError
from runner.app.config import RunnerConfig
from runner.app.execution import ApplicationExecutor

logger = logging.getLogger("careeragent_runner")


class TaskWorker:
    def __init__(self, config: RunnerConfig, client: RunnerClient, runner_id: str):
        self.config = config
        self.client = client
        self.runner_id = runner_id
        self.browser_mgr = BrowserManager(headless=config.browser_headless)
        self.executor = ApplicationExecutor(client=client)
        self.running = False

    async def run_once(self) -> bool:
        """Run a single polling & task execution iteration. Returns True if a task was executed."""
        try:
            # 1. Send runner heartbeat
            await self.client.send_heartbeat(self.runner_id)

            # 2. Claim next available task
            task = await self.client.claim_task(self.runner_id)
            if not task:
                return False

            task_id = task["id"]
            task_type = task["task_type"]
            app_id = task["application_id"]

            logger.info(f"Task Claimed! ID: {task_id} | Type: {task_type} | Application: {app_id}")
            print(f"\n[RUNNER] Task Claimed! ID: {task_id} | Type: {task_type}")

            # 3. Create browser context & execute
            context, page = await self.browser_mgr.get_page()
            try:
                status, result, error_msg, req_human = await self.executor.execute_task(task, page)

                # 4. Report task result to cloud API
                await self.client.submit_task_result(
                    task_id=task_id,
                    runner_id=self.runner_id,
                    status=status,
                    result=result,
                    error_message=error_msg,
                    requires_human_action=req_human,
                    message=f"Task executed by runner {self.runner_id}. Status: {status}",
                )

                if req_human:
                    logger.warning(f"ACTION REQUIRED for Task {task_id}: {error_msg}")
                    print(f"  └─ ⚠️ ACTION REQUIRED: {error_msg}")
                else:
                    logger.info(f"Task {task_id} completed with status: {status}")
                    print(f"  └─ ✅ Status: {status}")

            finally:
                await context.close()

            return True

        except RunnerClientError as e:
            logger.error(f"Runner API communication error: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected worker error: {e}")
            return False

    async def start(self):
        """Start the continuous polling loop."""
        self.running = True
        logger.info(f"CareerAgentOS Runner started. Polling interval: {self.config.poll_interval_seconds}s")
        print(f"CareerAgentOS Runner [ONLINE]")
        print(f"Runner ID: {self.runner_id}")
        print(f"API Target: {self.config.api_url}")
        print("Waiting for tasks...\n")

        await self.browser_mgr.start()
        try:
            while self.running:
                task_executed = await self.run_once()
                interval = 1 if task_executed else self.config.poll_interval_seconds
                await asyncio.sleep(interval)
        finally:
            await self.browser_mgr.close()
            logger.info("Runner stopped cleanly.")

    def stop(self):
        """Stop the polling loop."""
        self.running = False
