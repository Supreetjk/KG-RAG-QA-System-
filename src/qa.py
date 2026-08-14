"""Assemble retrieved context into a prompt and generate an answer via Claude or Gemini API."""

from __future__ import annotations

import os
from dotenv import load_dotenv

from . import config
from .retriever import RetrievalResult

# Load environment variables from .env file
load_dotenv()


def format_context(result: RetrievalResult) -> str:
    parts = []

    if result.triples:
        parts.append("Knowledge graph facts:")
        for subj, relation, obj in result.triples:
            parts.append(f"- {subj} --[{relation}]--> {obj}")
        parts.append("")

    if result.chunks:
        parts.append("Retrieved passages:")
        for chunk in result.chunks:
            parts.append(f"[{chunk.id} | source: {chunk.source}]\n{chunk.text}\n")

    return "\n".join(parts)


def build_prompt(question: str, result: RetrievalResult) -> str:
    context = format_context(result)
    return (
        "You are a precise question-answering assistant. Use ONLY the context below "
        "(knowledge graph facts and retrieved passages) to answer the question. "
        "Cite the passage id (e.g. [source.txt::chunk0]) or graph fact you relied on. "
        "If the context does not contain the answer, say so explicitly rather than guessing.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n\n"
        "Answer:"
    )


def answer(question: str, result: RetrievalResult) -> str:
    """Call the Gemini or Claude API to generate a grounded answer.
    Tries Gemini first (GEMINI_API_KEY), falls back to Claude (ANTHROPIC_API_KEY).
    """
    # Try Gemini first
    gemini_api_key = os.environ.get("GEMINI_API_KEY")
    if gemini_api_key:
        return _answer_with_gemini(question, result, gemini_api_key)
    
    # Fall back to Claude
    anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY")
    if anthropic_api_key:
        return _answer_with_claude(question, result, anthropic_api_key)
    
    raise RuntimeError(
        "Neither GEMINI_API_KEY nor ANTHROPIC_API_KEY is set. "
        "Add one to your .env file or export as environment variable."
    )


def _answer_with_gemini(question: str, result: RetrievalResult, api_key: str) -> str:
    """Generate answer using Google Gemini API."""
    try:
        import google.generativeai as genai
    except ImportError as e:
        raise RuntimeError(
            "The 'google-generativeai' package is required. "
            "Install it with: pip install google-generativeai"
        ) from e
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(config.GEMINI_MODEL)
    prompt = build_prompt(question, result)
    
    response = model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(
            max_output_tokens=config.MAX_ANSWER_TOKENS,
        )
    )
    
    return response.text


def _answer_with_claude(question: str, result: RetrievalResult, api_key: str) -> str:
    """Generate answer using Anthropic Claude API."""
    try:
        import anthropic
    except ImportError as e:
        raise RuntimeError(
            "The 'anthropic' package is required. "
            "Install it with: pip install anthropic"
        ) from e
    
    client = anthropic.Anthropic(api_key=api_key)
    prompt = build_prompt(question, result)
    response = client.messages.create(
        model=config.ANTHROPIC_MODEL,
        max_tokens=config.MAX_ANSWER_TOKENS,
        messages=[{"role": "user", "content": prompt}],
    )
    text_blocks = [block.text for block in response.content if block.type == "text"]
    return "\n".join(text_blocks)
