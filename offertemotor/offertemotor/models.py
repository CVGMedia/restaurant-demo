"""Typed data: client profiles and the structured outputs Claude must return."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ClientProfile(BaseModel):
    """Everything the AI needs to speak on behalf of one contractor."""

    id: str
    company: str
    trade: str                                  # e.g. "warmtepompen en zonnepanelen"
    region: str                                 # e.g. "provincie Antwerpen"
    language: Literal["nl-BE", "nl-NL"] = "nl-BE"
    owner_name: str                             # signs handoffs, gets alerts
    owner_email: str
    sender_name: str = "digitale assistent"     # AI Act: messages say they come from an AI assistant
    booking_url: str = ""                       # Cal.com / Calendly link for site visits
    services: list[str] = Field(default_factory=list)
    price_guidance: str = ""                    # what the AI may say about price ranges
    not_served: list[str] = Field(default_factory=list)  # jobs/regions to politely decline
    faq: dict[str, str] = Field(default_factory=dict)
    tone: str = "vriendelijk, kort, concreet, geen marketingtaal"
    followup_days: list[int] = Field(default_factory=lambda: [2, 5, 9, 16, 30])


Intent = Literal["book_visit", "ask_question", "handoff_human", "disqualify"]


class LeadReply(BaseModel):
    """Claude's answer to a new or ongoing lead conversation."""

    message: str = Field(description="The message to send to the customer, in the client's language.")
    job_type: str = Field(description="What the customer wants done, or 'onbekend'.")
    postcode: str = Field(description="Customer postcode if known, else ''.")
    timeline: str = Field(description="When they want it done, or 'onbekend'.")
    budget_signal: str = Field(description="Any budget info, or 'onbekend'.")
    lead_score: int = Field(description="1 (cold/unfit) to 5 (ready to buy, in region, clear job).")
    next_action: Intent
    reason: str = Field(description="One sentence for the contractor explaining the score/action.")


ReplyIntent = Literal[
    "accepts_quote", "question", "price_objection", "wants_to_wait",
    "chose_competitor", "not_interested", "unsubscribe", "other",
]


class InboundAnalysis(BaseModel):
    """Claude's read of a customer reply to a quote follow-up."""

    intent: ReplyIntent
    message: str = Field(description="Reply to send, or '' if a human must answer or none is needed.")
    escalate: bool = Field(description="True if the contractor must personally act (pricing, acceptance, complaints).")
    summary: str = Field(description="One sentence for the contractor.")


class FollowUp(BaseModel):
    message: str = Field(description="The follow-up message to send.")
