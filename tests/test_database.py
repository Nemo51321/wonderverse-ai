from wonderverse.database import Store

def test_queue_deduplicates_and_retries_failed_jobs(tmp_path):
    store=Store(tmp_path/"jobs.sqlite")
    job_id,created=store.enqueue("topic:day-1","shorts")
    assert created is True
    duplicate_id,created=store.enqueue("topic:day-1","shorts")
    assert duplicate_id==job_id
    assert created is False
    store.set_job(job_id,"failed",error="test failure")
    retry_id,created=store.enqueue("topic:day-1","shorts")
    assert retry_id==job_id
    assert created is True
    job=store.get_job(job_id)
    assert job["status"]=="queued"
    assert job["error"] is None

def test_job_state_and_publication_are_persistent(tmp_path):
    store=Store(tmp_path/"jobs.sqlite")
    job_id,_=store.enqueue("topic:day-2","long")
    store.set_job(job_id,"rendered","output/demo.mp4")
    assert store.get_job(job_id)["output_path"]=="output/demo.mp4"
    store.record_published("youtube-id","topic")
    store.record_published("youtube-id","topic")
    with store.connect() as db:
        assert db.execute("SELECT COUNT(*) FROM published").fetchone()[0]==1
