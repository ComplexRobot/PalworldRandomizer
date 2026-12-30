# The attempts of a run for restart_jobs_cases.py, as GitHub's API tells of them.
from job_result import job_results


# The jobs of a run with several attempts, as GitHub lists them, and the messages of their annotations.
class FakeAttempts:
    # Starts without an attempt.
    def __init__(self):
        self._jobs = []
        self._messages = {}

    # Adds an attempt with the jobs that ran in it, each its name, conclusion, steps and messages. A step is its name
    # and its conclusion. The attempt also lists the other jobs of the one before it, as copies without annotations.
    def add(self, *ran):
        number = self.count() + 1
        names = [name for name, *_ in ran]
        copies = [job for job in self.jobs_of(self.count()) if job["name"] not in names]
        listed = [*copies, *({"name": name, "conclusion": conclusion, "completed_at": f"attempt {number}",
            "steps": [{"number": place, "name": step, "conclusion": end} for place, (step, end) in enumerate(steps)]}
            for name, conclusion, steps, *_ in ran)]
        first_id = len(self._jobs) + 1
        self._jobs += [{**job, "id": job_id, "run_attempt": number} for job_id, job in enumerate(listed, first_id)]
        self._messages |= {first_id + len(copies) + place: messages for place, (_, _, _, *messages) in enumerate(ran)}
        return self

    # The number of attempts.
    def count(self):
        return max((job["run_attempt"] for job in self._jobs), default=0)

    # The jobs that GitHub lists for the attempt.
    def jobs_of(self, attempt):
        return [job for job in self._jobs if job["run_attempt"] == attempt]

    # The messages of the annotations of the job with the ID.
    def messages_of(self, job_id):
        return self._messages.get(job_id, [])

    # The results of the jobs at the end of the last attempt.
    def results(self):
        return job_results(self._jobs, self.count())
