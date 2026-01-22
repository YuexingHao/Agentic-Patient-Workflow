"""Chat API endpoints."""

import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..db.models import User, ChatSession as ChatSessionDB, ChatMessage as ChatMessageDB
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

def build_user_context(user: User) -> dict:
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
    current_user: User = Depends(get_current_user),
):
    """
    Send a message and get an AI response.

    If session_id is provided, continues that conversation.
    Otherwise, creates a new chat session.
    """
    llm = get_llm_client()
    user_id = str(current_user.id)

    # Get or create session
    if request.session_id:
        # Find session by matching string ID (MongoDB ObjectId comparison)
        sessions = await ChatSessionDB.find(ChatSessionDB.user_id == user_id).to_list()
        session = None
        for s in sessions:
            if str(s.id) == request.session_id:
                session = s
                break
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )
    else:
        # Create new session
        session = ChatSessionDB(
            user_id=user_id,
            title=request.message[:50] + ("..." if len(request.message) > 50 else ""),
        )
        await session.insert()

    # Get chat history for context
    history_messages = await ChatMessageDB.find(
        ChatMessageDB.session_id == str(session.id)
    ).sort("+created_at").to_list()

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
        session_id=str(session.id),
        role="user",
        content=request.message,
    )
    await user_msg.insert()

    # Save assistant response
    assistant_msg = ChatMessageDB(
        session_id=str(session.id),
        role="assistant",
        content=response_text,
    )
    await assistant_msg.insert()

    # Update session timestamp
    session.updated_at = datetime.utcnow()
    await session.save()

    return ChatResponse(
        session_id=str(session.id),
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


@router.post("/stream")
async def stream_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Stream a chat response via Server-Sent Events.

    Returns tokens as they are generated for a real-time chat experience.
    """
    llm = get_llm_client()
    user_id = str(current_user.id)

    # Get or create session
    if request.session_id:
        # Find session by matching string ID (MongoDB ObjectId comparison)
        sessions = await ChatSessionDB.find(ChatSessionDB.user_id == user_id).to_list()
        session = None
        for s in sessions:
            if str(s.id) == request.session_id:
                session = s
                break
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )
    else:
        # Create new session
        session = ChatSessionDB(
            user_id=user_id,
            title=request.message[:50] + ("..." if len(request.message) > 50 else ""),
        )
        await session.insert()

    # Get chat history for context
    history_messages = await ChatMessageDB.find(
        ChatMessageDB.session_id == str(session.id)
    ).sort("+created_at").to_list()

    chat_history = [
        {"role": msg.role, "content": msg.content}
        for msg in history_messages
    ]

    # Build user context
    user_context = build_user_context(current_user)

    # Save user message first
    user_msg = ChatMessageDB(
        session_id=str(session.id),
        role="user",
        content=request.message,
    )
    await user_msg.insert()

    async def event_generator():
        """Generate SSE events for streaming response."""
        full_response = ""

        try:
            # Send session_id first so frontend knows which session to use
            yield f"data: {json.dumps({'session_id': str(session.id)})}\n\n"

            # Stream tokens from LLM
            async for token in llm.chat_stream(
                message=request.message,
                chat_history=chat_history,
                user_context=user_context,
            ):
                full_response += token
                yield f"data: {json.dumps({'token': token})}\n\n"

            # Save assistant response after streaming completes
            assistant_msg = ChatMessageDB(
                session_id=str(session.id),
                role="assistant",
                content=full_response,
            )
            await assistant_msg.insert()

            # Update session timestamp
            session.updated_at = datetime.utcnow()
            await session.save()

            # Signal completion
            yield f"data: {json.dumps({'done': True})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.get("/sessions", response_model=list[ChatSession])
async def list_sessions(current_user: User = Depends(get_current_user)):
    """List all chat sessions for the current user."""
    user_id = str(current_user.id)

    sessions = await ChatSessionDB.find(
        ChatSessionDB.user_id == user_id
    ).sort("-updated_at").to_list()

    # Get message counts
    session_list = []
    for session in sessions:
        message_count = await ChatMessageDB.find(
            ChatMessageDB.session_id == str(session.id)
        ).count()

        session_list.append(ChatSession(
            id=str(session.id),
            title=session.title,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=message_count,
        ))

    return session_list


@router.get("/sessions/{session_id}", response_model=ChatHistory)
async def get_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
):
    """Get a chat session with all messages."""
    user_id = str(current_user.id)

    session = await ChatSessionDB.find_one(
        ChatSessionDB.user_id == user_id
    )

    # Try to find by matching the session_id string
    sessions = await ChatSessionDB.find(ChatSessionDB.user_id == user_id).to_list()
    session = None
    for s in sessions:
        if str(s.id) == session_id:
            session = s
            break

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )

    # Get messages
    messages = await ChatMessageDB.find(
        ChatMessageDB.session_id == str(session.id)
    ).sort("+created_at").to_list()

    return ChatHistory(
        session=ChatSession(
            id=str(session.id),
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
    current_user: User = Depends(get_current_user),
):
    """Delete a chat session and all its messages."""
    user_id = str(current_user.id)

    # Find the session
    sessions = await ChatSessionDB.find(ChatSessionDB.user_id == user_id).to_list()
    session = None
    for s in sessions:
        if str(s.id) == session_id:
            session = s
            break

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )

    # Delete all messages in the session
    await ChatMessageDB.find(
        ChatMessageDB.session_id == str(session.id)
    ).delete()

    # Delete the session
    await session.delete()

    return {"message": "Session deleted"}
