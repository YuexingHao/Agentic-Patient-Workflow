#!/usr/bin/env python3
"""
Two-stage Medical Q&A Pipeline:
1. User input → OpenAI → Initial response
2. OpenAI response → Refinement model → Improved response → User
"""

import os
from pathlib import Path

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

try:
    from openai import OpenAI
except ImportError:
    print("OpenAI package not installed. Install with: pip install openai")
    OpenAI = None

class MedicalQAPipeline:
    def __init__(self, openai_api_key, model_family="gpt-light"):
        """
        Initialize the medical Q&A pipeline using Novitas unified models.
        
        Args:
            openai_api_key: Your OpenAI API key
            model_family: Model family to use (gpt-light or bert-small)
        """
        # Initialize OpenAI client and model id
        self.openai_client = OpenAI(api_key=openai_api_key) if OpenAI else None
        # Prefer explicit env override; else consume model id produced by training; else fallback base
        self.fine_tuned_model_id = os.getenv("OPENAI_MODEL_ID")
        if not self.fine_tuned_model_id:
            model_id_file = Path("models/openai/model_id.txt")
            if model_id_file.exists():
                try:
                    self.fine_tuned_model_id = model_id_file.read_text().strip()
                except Exception:
                    self.fine_tuned_model_id = None
        self.base_model_id = os.getenv("OPENAI_BASE_MODEL", "gpt-4o-mini")
        
        # Initialize Novitas healthcare model
        self.model_family = model_family
        model_path = Path(f"models/general-health/{model_family}")
        
        if model_path.exists():
            print(f"Loading {model_family} healthcare model...")
            self.tokenizer = AutoTokenizer.from_pretrained(str(model_path))
            self.model = AutoModelForSeq2SeqLM.from_pretrained(str(model_path))
            self.model.eval()
            self.refinement_available = True
        else:
            print(f"Healthcare model not found at {model_path}")
            print("Will use OpenAI responses directly")
            self.refinement_available = False
    
    def get_openai_response(self, user_question):
        """Get initial response from OpenAI."""
        if not self.openai_client:
            return "OpenAI client not available. Please install openai package."
            
        try:
            model_to_use = self.fine_tuned_model_id or self.base_model_id
            response = self.openai_client.chat.completions.create(
                model=model_to_use,
                messages=[
                    {"role": "system", "content": "You are a helpful medical assistant. Provide general medical information and advice, but always recommend consulting healthcare professionals for specific medical concerns."},
                    {"role": "user", "content": user_question}
                ],
                max_tokens=300,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"OpenAI API error: {e}")
            return "I'm sorry, I'm having trouble accessing medical information right now. Please consult a healthcare professional."
    
    def refine_response(self, openai_response):
        """Refine the OpenAI response using Novitas healthcare model."""
        if not self.refinement_available:
            return openai_response
        
        try:
            # Tokenize the OpenAI response
            inputs = self.tokenizer(openai_response, return_tensors="pt", truncation=True, max_length=256)
            
            # Generate refined response
            with torch.no_grad():
                outputs = self.model.generate(
                    input_ids=inputs["input_ids"],
                    attention_mask=inputs["attention_mask"],
                    max_length=256,
                    num_beams=4,
                    early_stopping=True,
                    pad_token_id=self.tokenizer.pad_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                    do_sample=True,
                    temperature=0.7,
                    top_p=0.9
                )
            
            # Decode the refined response
            refined_response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return refined_response
            
        except Exception as e:
            print(f"Refinement error: {e}")
            return openai_response  # Fallback to original response
    
    def process_question(self, user_question, show_stages=False):
        """
        Process a medical question through the two-stage pipeline.
        
        Args:
            user_question: The user's medical question
            show_stages: Whether to show intermediate stages
            
        Returns:
            Final refined response
        """
        if show_stages:
            print(f"\n{'='*60}")
            print(f"User Question: {user_question}")
            print(f"{'='*60}")
        
        # Stage 1: Get OpenAI response
        openai_response = self.get_openai_response(user_question)
        if show_stages:
            print(f"\nStage 1 - OpenAI Response:")
            print(f"{openai_response}")
        
        # Stage 2: Refine the response
        refined_response = self.refine_response(openai_response)
        if show_stages:
            print(f"\nStage 2 - Refined Response:")
            print(f"{refined_response}")
            print(f"\n{'='*60}")
        
        return refined_response

def interactive_chat(api_key):
    """Run an interactive chat session."""
    pipeline = MedicalQAPipeline(api_key)
    
    print("\n" + "="*60)
    print("Novitas Healthcare Q&A Pipeline (OpenAI + Healthcare Models)")
    print("Type 'quit' to exit, 'stages' to toggle stage visibility")
    print("="*60)
    
    show_stages = False
    
    while True:
        try:
            question = input("\nYou: ").strip()
            if question.lower() in ['quit', 'exit', 'q']:
                break
            if question.lower() == 'stages':
                show_stages = not show_stages
                print(f"Stage visibility: {'ON' if show_stages else 'OFF'}")
                continue
            if not question:
                continue
            
            response = pipeline.process_question(question, show_stages=show_stages)
            print(f"Assistant: {response}")
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")

def test_pipeline(api_key):
    """Test the pipeline with sample questions."""
    pipeline = MedicalQAPipeline(api_key)
    
    test_questions = [
        "I have a persistent headache for the past 3 days. What could be causing this?",
        "My chest feels tight when I exercise. Should I be concerned?",
        "I've been feeling very tired and have no appetite. What might this indicate?",
        "My throat is sore and I have difficulty swallowing. What should I do?",
        "I have pain in my lower back that radiates down my leg. What could this be?"
    ]
    
    print("\n" + "="*60)
    print("Testing Novitas Healthcare Q&A Pipeline")
    print("="*60)
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n{i}. Question: {question}")
        response = pipeline.process_question(question, show_stages=True)
        print(f"\nFinal Response: {response}")
        print("-" * 60)

if __name__ == "__main__":
    import sys

    # Get OpenAI API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Please set your OpenAI API key:")
        print("export OPENAI_API_KEY='your-api-key-here'")
        sys.exit(1)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        interactive_chat(api_key)
    else:
        test_pipeline(api_key) 