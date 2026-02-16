from fastapi import APIRouter, HTTPException, status, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.dependency import get_database_session
from app.modules.questions.schemas import (
    CreateQuestionRequest,
    UpdateQuestionRequest,
    QuestionResponse,
    QuestionSecureResponse,
    ReorderQuestionsRequest,
    QuestionListResponse
)
from app.services.question_service import QuestionService
from app.services.test_service import TestService
from app.repositories.question_repository import QuestionRepository
from app.repositories.test_repository import TestRepository
from app.core.auth_middleware import get_current_user, get_optional_current_user
import uuid

router = APIRouter(prefix="/questions", tags=["Questions"])


@router.post("/tests/{test_id}", response_model=QuestionResponse)
async def create_question(
    test_id: str = Path(..., description="Test ID"),
    question_data: CreateQuestionRequest = None,
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Create a new question for a test"""
    
    try:
        test_uuid = uuid.UUID(test_id)
        
        question_repo = QuestionRepository(session)
        test_repo = TestRepository(session)
        question_service = QuestionService(question_repo, test_repo)
        
        question = await question_service.create_question(
            test_id=test_uuid,
            creator_id=current_user.id,
            question_text=question_data.question,
            question_type=question_data.type,
            options=question_data.options_json,
            correct_answer=question_data.correct_answer,
            difficulty=question_data.difficulty
        )
        
        if not question:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test not found or permission denied"
            )
        
        return QuestionResponse(
            id=str(question.id),
            question=question.question,
            type=question.type,
            options_json=question.options_json,
            difficulty=question.difficulty,
            order_index=question.order_index,
            correct_answer=question.correct_answer
        )
        
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create question"
        )


@router.get("/tests/{test_id}", response_model=QuestionListResponse)
async def get_test_questions(
    test_id: str = Path(..., description="Test ID"),
    current_user = Depends(get_optional_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Get questions for a test"""
    
    try:
        test_uuid = uuid.UUID(test_id)
        
        question_repo = QuestionRepository(session)
        test_repo = TestRepository(session)
        question_service = QuestionService(question_repo, test_repo)
        
        # Check if user is the test creator to include answers
        include_answers = False
        if current_user:
            test = await test_repo.get(test_uuid)
            include_answers = test and test.creator_id == current_user.id
        
        questions = await question_service.get_test_questions(
            test_id=test_uuid,
            creator_id=current_user.id if current_user else None,
            include_answers=include_answers
        )
        
        if include_answers:
            question_responses = [
                QuestionResponse(
                    id=str(q.id),
                    question=q.question,
                    type=q.type,
                    options_json=q.options_json,
                    difficulty=q.difficulty,
                    order_index=q.order_index,
                    correct_answer=q.correct_answer
                )
                for q in questions
            ]
        else:
            question_responses = [
                QuestionResponse(
                    id=str(q.id),
                    question=q.question,
                    type=q.type,
                    options_json=q.options_json,
                    difficulty=q.difficulty,
                    order_index=q.order_index
                )
                for q in questions
            ]
        
        return QuestionListResponse(
            questions=question_responses,
            total=len(questions)
        )
        
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get questions"
        )


@router.put("/{question_id}", response_model=QuestionResponse)
async def update_question(
    question_id: str = Path(..., description="Question ID"),
    question_data: UpdateQuestionRequest = None,
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Update a question"""
    
    try:
        question_uuid = uuid.UUID(question_id)
        
        question_repo = QuestionRepository(session)
        test_repo = TestRepository(session)
        question_service = QuestionService(question_repo, test_repo)
        
        # Filter out None values
        update_data = {k: v for k, v in question_data.dict().items() if v is not None}
        
        updated_question = await question_service.update_question(
            question_id=question_uuid,
            creator_id=current_user.id,
            update_data=update_data
        )
        
        if not updated_question:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Question not found or permission denied"
            )
        
        return QuestionResponse(
            id=str(updated_question.id),
            question=updated_question.question,
            type=updated_question.type,
            options_json=updated_question.options_json,
            difficulty=updated_question.difficulty,
            order_index=updated_question.order_index,
            correct_answer=updated_question.correct_answer
        )
        
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid question ID"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update question"
        )


@router.post("/tests/{test_id}/reorder")
async def reorder_questions(
    test_id: str = Path(..., description="Test ID"),
    reorder_data: ReorderQuestionsRequest = None,
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Reorder questions in a test"""
    
    try:
        test_uuid = uuid.UUID(test_id)
        
        question_repo = QuestionRepository(session)
        test_repo = TestRepository(session)
        question_service = QuestionService(question_repo, test_repo)
        
        success = await question_service.reorder_questions(
            test_id=test_uuid,
            creator_id=current_user.id,
            question_orders=reorder_data.questions
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test not found or permission denied"
            )
        
        return {"message": "Questions reordered successfully"}
        
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reorder questions"
        )


@router.delete("/{question_id}")
async def delete_question(
    question_id: str = Path(..., description="Question ID"),
    current_user = Depends(get_current_user),
    session: AsyncSession = Depends(get_database_session)
):
    """Delete a question"""
    
    try:
        question_uuid = uuid.UUID(question_id)
        
        question_repo = QuestionRepository(session)
        test_repo = TestRepository(session)
        question_service = QuestionService(question_repo, test_repo)
        
        deleted = await question_service.delete_question(
            question_id=question_uuid,
            creator_id=current_user.id
        )
        
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Question not found or permission denied"
            )
        
        return {"message": "Question deleted successfully"}
        
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid question ID"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete question"
        )