"""
Background workers for handling async tasks
Uses Dramatiq for task queue management
"""

import dramatiq
from dramatiq.brokers.redis import RedisBroker
from app.core.config import REDIS_URL
from app.utils.redis import redis_client
from app.services.session_service import SessionService
from app.repositories.session_repository import SessionRepository
from app.repositories.test_repository import TestRepository
from app.db.database import async_session
import logging
from datetime import datetime

# Set up broker
redis_broker = RedisBroker(url=REDIS_URL)
dramatiq.set_broker(redis_broker)

logger = logging.getLogger(__name__)


@dramatiq.actor(queue_name="cleanup", max_retries=3)
async def cleanup_expired_sessions():
    """Background task to cleanup expired sessions"""
    try:
        async with async_session() as session:
            session_repo = SessionRepository(session)
            test_repo = TestRepository(session)
            session_service = SessionService(session_repo, test_repo)
            
            cleaned_count = await session_service.cleanup_expired_sessions()
            
            logger.info(f"Cleaned up {cleaned_count} expired sessions at {datetime.utcnow()}")
            return cleaned_count
            
    except Exception as e:
        logger.error(f"Failed to cleanup expired sessions: {e}")
        raise


@dramatiq.actor(queue_name="email", max_retries=5)
async def send_result_email(user_email: str, test_name: str, score: int, submission_id: str):
    """Send result email to user"""
    try:
        # TODO: Implement email service
        logger.info(f"Sending result email to {user_email} for test {test_name}, score: {score}%")
        
        # Placeholder for actual email implementation
        await _send_email(
            to=user_email,
            subject=f"Test Results - {test_name}",
            content=f"Your score: {score}%. Submission ID: {submission_id}"
        )
        
    except Exception as e:
        logger.error(f"Failed to send result email to {user_email}: {e}")
        raise


@dramatiq.actor(queue_name="analytics", max_retries=3)
async def update_test_analytics(test_id: str, new_score: int):
    """Update test analytics after new submission"""
    try:
        # TODO: Implement analytics service
        logger.info(f"Updating analytics for test {test_id} with new score {new_score}")
        
        # Placeholder for analytics update
        
    except Exception as e:
        logger.error(f"Failed to update analytics for test {test_id}: {e}")
        raise


@dramatiq.actor(queue_name="ai", max_retries=3, time_limit=60000)  # 60 seconds
async def generate_questions_with_ai(test_id: str, topic: str, difficulty: str, count: int, question_type: str):
    """Generate questions using AI"""
    try:
        # TODO: Implement AI question generation
        logger.info(f"Generating {count} {difficulty} {question_type} questions for topic: {topic}")
        
        # Placeholder for AI service integration
        
    except Exception as e:
        logger.error(f"Failed to generate AI questions: {e}")
        raise


# Scheduled tasks
@dramatiq.actor(queue_name="scheduled")
async def periodic_cleanup():
    """Periodic cleanup task - runs every hour"""
    await cleanup_expired_sessions.send()


async def _send_email(to: str, subject: str, content: str):
    """Placeholder email function"""
    # TODO: Implement with actual email service
    logger.info(f"EMAIL: To={to}, Subject={subject}")
    pass