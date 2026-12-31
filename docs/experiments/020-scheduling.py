"""Run independently of the chat worker. All times are milliseconds."""
import asyncio
import time


async def measure(blocking):
    loop = asyncio.get_running_loop()
    started = asyncio.Event()
    ticks = []

    async def observer():
        started.set()
        for _ in range(10):
            await asyncio.sleep(0.020)
            ticks.append(loop.time())

    task = asyncio.create_task(observer())
    await started.wait()  # First timer is armed before either wait starts.
    start = loop.time()
    if blocking:
        time.sleep(0.200)
    else:
        await asyncio.sleep(0.200)
    finish = loop.time()
    await task
    print("blocking" if blocking else "async",
          "elapsed", round(1000 * (finish - start), 1),
          "first tick", round(1000 * (ticks[0] - start), 1),
          "ticks during wait", sum(start <= tick < finish for tick in ticks))


async def main():
    for blocking in (True, False, False, True):
        await measure(blocking)


if __name__ == "__main__":
    asyncio.run(main())
