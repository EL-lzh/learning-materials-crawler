import schedule
import time


def maybe_run_daily(run_time: str, job_fn):
    schedule.every().day.at(run_time).do(job_fn)
    while True:
        schedule.run_pending()
        time.sleep(1)


