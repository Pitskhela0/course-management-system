from asgiref.sync import async_to_sync
from celery import shared_task, group
from channels.layers import get_channel_layer
from django.core.mail import send_mail
from django.core.exceptions import ObjectDoesNotExist


@shared_task(bind=True, max_retries=5, retry_backoff=True, retry_jitter=True)
def send_email(self, user_email, subject, message):
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=None,
            recipient_list=[user_email],
            fail_silently=False
        )
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task
def send_email_to_students(student_emails: list[str], subject: str, message: str):
    tasks = group(
        send_email.s(email, subject, message)
        for email in student_emails
    )
    tasks.apply_async()


@shared_task(bind=True, max_retries=5, retry_backoff=True, retry_jitter=True)
def send_reminder(self, user_email, subject, message, meeting_url):
    try:
        send_mail(
            subject=subject,
            message=f"{message}\n\nMeeting URL: {meeting_url}",
            from_email=None,
            recipient_list=[user_email],
            fail_silently=False
        )
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, retry_backoff=True)
def send_reminder_to_students(self, student_emails: list[str], subject: str, message: str, lecture_id: int):
    from .models import Lecture

    try:
        lecture = Lecture.objects.get(id=lecture_id)
    except ObjectDoesNotExist:
        send_email_to_students.delay(
            student_emails,
            "Lecture canceled",
            "The lecture has been canceled."
        )
        return

    if not lecture.meeting_url:
        ensure_zoom_meeting.delay(lecture_id)
        raise self.retry()

    tasks = group(
        send_reminder.s(email, subject, message, lecture.meeting_url)
        for email in student_emails
    )
    tasks.apply_async()

    channel_layer = get_channel_layer()
    async_to_sync(
        channel_layer.group_send
    )
    (
        f"course_{lecture.course_id}",
        {
            "type": "lecture_starting_soon",
            "lecture": {
                "id": lecture.id,
                "topic": lecture.topic,
                "starts_at": lecture.starts_at.isoformat(),
                "meeting_url": lecture.meeting_url,
            },
            "minutes": 60,
        }
    )


@shared_task(bind=True, max_retries=3, retry_backoff=True)
def ensure_zoom_meeting(self, lecture_id: int):
    from .models import Lecture
    from zoom_client import create_zoom_meeting

    try:
        lecture = Lecture.objects.get(id=lecture_id)
    except ObjectDoesNotExist:
        return

    if lecture.meeting_url:
        return

    data = create_zoom_meeting(
        topic=lecture.topic,
        starts_at=lecture.starts_at
    )

    lecture.meeting_url = data["join_url"]
    lecture.save(update_fields=["meeting_url"])
