"""Chat API endpoints."""

from datetime import datetime
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_db, ChatSessionDB, ChatMessageDB, UserDB
from ..auth import get_current_user
from ..integrations.llm_client import get_llm_client


router = APIRouter(prefix="/chat", tags=["chat"])


# ============================================================================
# Request/Response Models
# ============================================================================

class ChatMessage(BaseModel):
    """A single chat message."""
    role: str  # "user" or "assistant"
    content: str
    created_at: Optional[datetime] = None


class ChatRequest(BaseModel):
    """Request to send a chat message."""
    message: str
    session_id: Optional[str] = None  # If None, creates new session


class ChatResponse(BaseModel):
    """Response from chat endpoint."""
    session_id: str
    message: ChatMessage
    response: ChatMessage


class ChatSession(BaseModel):
    """Chat session summary."""
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int

    class Config:
        from_attributes = True


class ChatHistory(BaseModel):
    """Full chat session with messages."""
    session: ChatSession
    messages: list[ChatMessage]


# ============================================================================
# Helper Functions
# ============================================================================

def build_user_context(user: UserDB) -> dict:
    """Build user context for LLM from database user."""
    context = {
        "name": f"{user.first_name} {user.last_name}",
    }
    
    if user.date_of_birth:
        # Calculate age from DOB
        from datetime import date
        try:
            dob = date.fromisoformat(user.date_of_birth)
            today = date.today()
            age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            context["age"] = age
        except ValueError:
            pass
    
    if user.medical_record:
        if user.medical_record.get("conditions"):
            context["conditions"] = [c.get("name", "") for c in user.medical_record["conditions"]]
        if user.medical_record.get("medications"):
            context["medications"] = [m.get("name", "") for m in user.medical_record["medications"]]
        if user.medical_record.get("allergies"):
            context["allergies"] = [a.get("allergen", "") for a in user.medical_record["allergies"]]
    
    return context


# ============================================================================
# Endpoints
# ============================================================================

@router.post("", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message and get an AI response.
    
    If session_id is provided, continues that conversation.
    Otherwise, creates a new chat session.
    """
    llm = get_llm_client()
    
    # Get or create session
    if request.session_id:
        result = await db.execute(
            select(ChatSessionDB)
            .where(ChatSessionDB.id == request.session_id)
            .where(ChatSessionDB.user_id == current_user.id)
        )
        session = result.scalar_one_or_none()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )
    else:
        # Create new session
        session = ChatSessionDB(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            title=request.message[:50] + ("..." if len(request.message) > 50 else ""),
        )
        db.add(session)
    
    # Get chat history for context
    result = await db.execute(
        select(ChatMessageDB)
        .where(ChatMessageDB.session_id == session.id)
        .order_by(ChatMessageDB.created_at)
    )
    history_messages = result.scalars().all()
    
    chat_history = [
        {"role": msg.role, "content": msg.content}
        for msg in history_messages
    ]
    
    # Build user context
    user_context = build_user_context(current_user)
    
    # Get LLM response
    response_text = llm.chat(
        message=request.message,
        chat_history=chat_history,
        user_context=user_context,
    )
    
    # Save user message
    user_msg = ChatMessageDB(
        id=str(uuid.uuid4()),
        session_id=session.id,
        role="user",
        content=request.message,
    )
    db.add(user_msg)
    
    # Save assistant response
    assistant_msg = ChatMessageDB(
        id=str(uuid.uuid4()),
        session_id=session.id,
        role="assistant",
        content=response_text,
    )
    db.add(assistant_msg)
    
    # Update session timestamp
    session.updated_at = datetime.utcnow()
    
    await db.commit()
    
    return ChatResponse(
        session_id=session.id,
        message=ChatMessage(
            role="user",
            content=request.message,
            created_at=user_msg.created_at,
        ),
        response=ChatMessage(
            role="assistant",
            content=response_text,
            created_at=assistant_msg.created_at,
        ),
    )


@router.get("/sessions", response_model=list[ChatSession])
async def list_sessions(
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all chat sessions for the current user."""
    result = await db.execute(
        select(ChatSessionDB)
        .where(ChatSessionDB.user_id == current_user.id)
        .order_by(ChatSessionDB.updated_at.desc())
    )
    sessions = result.scalars().all()
    
    # Get message counts
    session_list = []
    for session in sessions:
        result = await db.execute(
            select(ChatMessageDB)
            .where(ChatMessageDB.session_id == session.id)
        )
        messages = result.scalars().all()
        session_list.append(ChatSession(
            id=session.id,
            title=session.title,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=len(messages),
        ))
    
    return session_list


@router.get("/sessions/{session_id}", response_model=ChatHistory)
async def get_session(
    session_id: str,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a chat session with all messages."""
    result = await db.execute(
        select(ChatSessionDB)
        .where(ChatSessionDB.id == session_id)
        .where(ChatSessionDB.user_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    # Get messages
    result = await db.execute(
        select(ChatMessageDB)
        .where(ChatMessageDB.session_id == session_id)
        .order_by(ChatMessageDB.created_at)
    )
    messages = result.scalars().all()
    
    return ChatHistory(
        session=ChatSession(
            id=session.id,
            title=session.title,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=len(messages),
        ),
        messages=[
            ChatMessage(
                role=msg.role,
                content=msg.content,
                created_at=msg.created_at,
            )
            for msg in messages
        ],
    )


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a chat session and all its messages."""
    result = await db.execute(
        select(ChatSessionDB)
        .where(ChatSessionDB.id == session_id)
        .where(ChatSessionDB.user_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    await db.delete(session)
    await db.commit()
    
    return {"message": "Session deleted"}
