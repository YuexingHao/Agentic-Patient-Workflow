"""LLM client using Hugging Face Inference API.

Provides chat functionality using open source models hosted on Hugging Face.
Can be swapped to custom models later when Yuexing's pipeline is ready.
"""

import asyncio
import os
import random
from typing import AsyncGenerator, Optional

from huggingface_hub import InferenceClient


# Default model - can be overridden via environment
DEFAULT_MODEL = "mistralai/Mistral-7B-Instruct-v0.2"

# System prompt for health-focused conversations
HEALTH_SYSTEM_PROMPT = """You are Novitas, a friendly and knowledgeable AI health assistant. Your role is to:

1. Help users understand their health concerns through thoughtful questions
2. Provide general health information (not medical advice or diagnosis)
3. Help users prepare for doctor visits
4. Explain medical terms in simple language
5. Suggest when users should seek professional medical care

Important guidelines:
- Always remind users you're not a substitute for professional medical advice
- Be empathetic and supportive
- Ask clarifying questions to better understand their situation
- If symptoms sound serious (chest pain, difficulty breathing, severe pain), immediately recommend seeking emergency care
- Never diagnose conditions or prescribe treatments
- Focus on education and empowerment

User context will be provided to personalize responses when available."""


# Demo responses for when no HF token is available
DEMO_RESPONSES = {
    "headache": """I'm sorry to hear you're experiencing headaches. Headaches can have many causes, and I'd like to help you understand yours better.

**A few questions to consider:**
- How long have you been having these headaches?
- Where exactly do you feel the pain (forehead, temples, back of head)?
- Are they accompanied by any other symptoms like nausea, sensitivity to light, or vision changes?

**Common causes include:**
• Tension and stress
• Dehydration
• Poor sleep
• Eye strain from screens
• Caffeine withdrawal

**When to seek immediate care:**
If you experience sudden severe headache, headache with fever and stiff neck, or headache after a head injury, please seek medical attention right away.

Would you like me to help you find a primary care physician or neurologist in your area?""",

    "find": """I'd be happy to help you find a healthcare provider! 

Based on your profile and location, I can search our network of providers. Here's what I can help with:

**To find the right match, please tell me:**
1. What type of specialist are you looking for?
2. Do you have any preferences for gender, languages spoken, or scheduling availability?
3. Is telehealth an option for you?

You can also use our **Find Providers** feature in the sidebar to search by specialty and location directly.

💡 **Tip:** I can check if providers are in-network with your insurance to help you avoid surprise costs.""",

    "preventive": """Great question! Preventive care is so important for staying healthy. Based on general guidelines, here are some preventive care items to consider:

**Annual Check-ups:**
- Yearly physical exam with your primary care physician
- Blood pressure screening
- Cholesterol check (every 4-6 years for most adults)

**Important Screenings:**
- Dental check-up and cleaning (every 6 months)
- Eye exam (every 1-2 years)
- Skin cancer screening (annual self-exam + dermatologist visit)

**Immunizations:**
- Annual flu shot
- COVID-19 boosters as recommended
- Tdap booster (every 10 years)

Looking at your benefits, you may have preventive care visits covered at **100%** - that's a great benefit to use!

Would you like me to check which preventive care benefits you have available?""",

    "default": """Thank you for reaching out! I'm Novitas, your AI health assistant. I'm here to help you navigate your healthcare journey.

I can help you with:
• **Understanding symptoms** - I'll ask questions to help you describe your concerns to a doctor
• **Finding providers** - Search for specialists in your network
• **Using your benefits** - Discover what your insurance covers
• **Preparing for visits** - Get ready for your appointments

*Please note: I provide health information, not medical advice. Always consult a healthcare professional for medical decisions.*

How can I assist you today?"""
}


class DemoLLMClient:
    """Demo LLM client that provides intelligent responses without API."""

    def chat(
        self,
        message: str,
        chat_history: Optional[list[dict]] = None,
        user_context: Optional[dict] = None,
        max_tokens: int = 512,
    ) -> str:
        """Generate a demo response based on message keywords."""
        message_lower = message.lower()

        # Match keywords to responses
        if any(word in message_lower for word in ["headache", "head", "pain", "hurts", "ache"]):
            return DEMO_RESPONSES["headache"]
        elif any(word in message_lower for word in ["find", "search", "doctor", "specialist", "dermatologist", "cardiologist"]):
            return DEMO_RESPONSES["find"]
        elif any(word in message_lower for word in ["preventive", "checkup", "screening", "vaccine", "annual"]):
            return DEMO_RESPONSES["preventive"]
        else:
            return DEMO_RESPONSES["default"]

    async def chat_stream(
        self,
        message: str,
        chat_history: Optional[list[dict]] = None,
        user_context: Optional[dict] = None,
        max_tokens: int = 512,
    ) -> AsyncGenerator[str, None]:
        """Stream a demo response token by token."""
        response = self.chat(message, chat_history, user_context, max_tokens)

        # Simulate streaming by yielding words with small delays
        words = response.split(' ')
        for i, word in enumerate(words):
            # Add space before word (except first word)
            if i > 0:
                yield ' '
            yield word
            # Small delay to simulate streaming (20-50ms per word)
            await asyncio.sleep(random.uniform(0.02, 0.05))


class LLMClient:
    """Client for Hugging Face Inference API."""
    
    def __init__(self, model_id: str | None = None):
        """Initialize the LLM client.
        
        Args:
            model_id: Hugging Face model ID. Defaults to Mistral-7B-Instruct.
        """
        self.model_id = model_id or os.getenv("HF_MODEL_ID", DEFAULT_MODEL)
        self.token = os.getenv("HF_TOKEN")
        self.client = InferenceClient(model=self.model_id, token=self.token) if self.token else None
    
    def _build_system_prompt(self, user_context: Optional[dict] = None) -> str:
        """Build system prompt with optional user context."""
        prompt = HEALTH_SYSTEM_PROMPT
        
        if user_context:
            prompt += "\n\nUser context:"
            if user_context.get("name"):
                prompt += f"\n- Name: {user_context['name']}"
            if user_context.get("age"):
                prompt += f"\n- Age: {user_context['age']}"
            if user_context.get("conditions"):
                prompt += f"\n- Known conditions: {', '.join(user_context['conditions'])}"
            if user_context.get("medications"):
                prompt += f"\n- Current medications: {', '.join(user_context['medications'])}"
            if user_context.get("allergies"):
                prompt += f"\n- Allergies: {', '.join(user_context['allergies'])}"
        
        return prompt
    
    def chat(
        self,
        message: str,
        chat_history: Optional[list[dict]] = None,
        user_context: Optional[dict] = None,
        max_tokens: int = 512,
    ) -> str:
        """Send a message and get a response.
        
        Falls back to demo mode if no HF token is configured.
        """
        # Use demo mode if no client/token
        if not self.client:
            demo = DemoLLMClient()
            return demo.chat(message, chat_history, user_context, max_tokens)
        
        system_prompt = self._build_system_prompt(user_context)
        
        try:
            messages = [{"role": "system", "content": system_prompt}]
            
            if chat_history:
                for msg in chat_history[-10:]:
                    messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })
            
            messages.append({"role": "user", "content": message})
            
            response = self.client.chat_completion(
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7,
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            # Fallback to demo mode on error
            demo = DemoLLMClient()
            return demo.chat(message, chat_history, user_context, max_tokens)

    async def chat_stream(
        self,
        message: str,
        chat_history: Optional[list[dict]] = None,
        user_context: Optional[dict] = None,
        max_tokens: int = 512,
    ) -> AsyncGenerator[str, None]:
        """Stream chat response token by token.

        Falls back to demo mode if no HF token is configured.
        """
        # Use demo mode if no client/token
        if not self.client:
            demo = DemoLLMClient()
            async for token in demo.chat_stream(message, chat_history, user_context, max_tokens):
                yield token
            return

        system_prompt = self._build_system_prompt(user_context)

        try:
            messages = [{"role": "system", "content": system_prompt}]

            if chat_history:
                for msg in chat_history[-10:]:
                    messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })

            messages.append({"role": "user", "content": message})

            # Use streaming with HuggingFace
            for token in self.client.chat_completion(
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7,
                stream=True,
            ):
                if token.choices[0].delta.content:
                    yield token.choices[0].delta.content

        except Exception as e:
            # Fallback to demo mode on error
            demo = DemoLLMClient()
            async for token in demo.chat_stream(message, chat_history, user_context, max_tokens):
                yield token


# Singleton instance for the application
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """Get or create the LLM client singleton."""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
