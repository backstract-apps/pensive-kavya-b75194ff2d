from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def delete_loan_payments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LoanPayments)
    query = query.filter(and_(models.LoanPayments.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        loan_payments_deleted = record_to_delete.to_dict()
    else:
        loan_payments_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_payments_deleted": loan_payments_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """t-fVVwz0t2mzUVh0WzdzcJc4KPpuyXI5UAGXX5bfZig=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def put_loan_applications_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutLoanApplicationsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    loan_amount: float = raw_data.loan_amount
    loan_purpose: str = raw_data.loan_purpose
    tenure_months: Union[int, float] = raw_data.tenure_months
    interest_rate: float = raw_data.interest_rate
    status: str = raw_data.status
    reviewed_by: Union[int, float] = raw_data.reviewed_by
    decision_notes: str = raw_data.decision_notes
    applied_at_dt: str = convert_to_datetime(raw_data.applied_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.LoanApplications)
    query = query.filter(and_(models.LoanApplications.id == id))
    loan_applications_edited_record = query.first()

    if loan_applications_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "user_id": user_id,
            "loan_amount": loan_amount,
            "reviewed_by": reviewed_by,
            "loan_purpose": loan_purpose,
            "applied_at_dt": applied_at_dt,
            "created_at_dt": created_at_dt,
            "interest_rate": interest_rate,
            "tenure_months": tenure_months,
            "updated_at_dt": updated_at_dt,
            "decision_notes": decision_notes,
        }.items():
            setattr(loan_applications_edited_record, key, value)

        db.commit()

        db.refresh(loan_applications_edited_record)

        loan_applications_edited_record = (
            loan_applications_edited_record.to_dict()
            if hasattr(loan_applications_edited_record, "to_dict")
            else vars(loan_applications_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_applications_edited_record": loan_applications_edited_record},
    }
    return res


async def delete_loan_applications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LoanApplications)
    query = query.filter(and_(models.LoanApplications.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        loan_applications_deleted = record_to_delete.to_dict()
    else:
        loan_applications_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_applications_deleted": loan_applications_deleted},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_loan_payments(
    request: Request,
    db: Session,
):

    query = db.query(models.LoanPayments)

    loan_payments_all = query.all()
    loan_payments_all = (
        [new_data.to_dict() for new_data in loan_payments_all]
        if loan_payments_all
        else loan_payments_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_payments_all": loan_payments_all},
    }
    return res


async def get_repayment_schedules(
    request: Request,
    db: Session,
):

    query = db.query(models.RepaymentSchedules)

    repayment_schedules_all = query.all()
    repayment_schedules_all = (
        [new_data.to_dict() for new_data in repayment_schedules_all]
        if repayment_schedules_all
        else repayment_schedules_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"repayment_schedules_all": repayment_schedules_all},
    }
    return res


async def get_loan_payments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LoanPayments)
    query = query.filter(and_(models.LoanPayments.id == id))

    loan_payments_one = query.first()

    loan_payments_one = (
        (
            loan_payments_one.to_dict()
            if hasattr(loan_payments_one, "to_dict")
            else vars(loan_payments_one)
        )
        if loan_payments_one
        else loan_payments_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_payments_one": loan_payments_one},
    }
    return res


async def post_loan_payments(
    request: Request,
    db: Session,
    raw_data: schemas.PostLoanPayments,
):
    schedule_id: Union[int, float] = raw_data.schedule_id
    amount: float = raw_data.amount
    payment_date_dt: str = convert_to_datetime(raw_data.payment_date_dt)
    status: str = raw_data.status
    transaction_id: str = raw_data.transaction_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "amount": amount,
        "status": status,
        "schedule_id": schedule_id,
        "created_at_dt": created_at_dt,
        "transaction_id": transaction_id,
        "payment_date_dt": payment_date_dt,
    }
    new_loan_payments = models.LoanPayments(**record_to_be_added)
    db.add(new_loan_payments)
    db.commit()
    db.refresh(new_loan_payments)
    loan_payments_inserted_record = new_loan_payments.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_payments_inserted_record": loan_payments_inserted_record},
    }
    return res


async def put_loan_payments_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutLoanPaymentsId,
):
    id: str = raw_data.id
    schedule_id: Union[int, float] = raw_data.schedule_id
    amount: float = raw_data.amount
    payment_date_dt: str = convert_to_datetime(raw_data.payment_date_dt)
    status: str = raw_data.status
    transaction_id: str = raw_data.transaction_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.LoanPayments)
    query = query.filter(and_(models.LoanPayments.id == id))
    loan_payments_edited_record = query.first()

    if loan_payments_edited_record:
        for key, value in {
            "id": id,
            "amount": amount,
            "status": status,
            "schedule_id": schedule_id,
            "created_at_dt": created_at_dt,
            "transaction_id": transaction_id,
            "payment_date_dt": payment_date_dt,
        }.items():
            setattr(loan_payments_edited_record, key, value)

        db.commit()

        db.refresh(loan_payments_edited_record)

        loan_payments_edited_record = (
            loan_payments_edited_record.to_dict()
            if hasattr(loan_payments_edited_record, "to_dict")
            else vars(loan_payments_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_payments_edited_record": loan_payments_edited_record},
    }
    return res


async def get_repayment_schedules_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.RepaymentSchedules)
    query = query.filter(and_(models.RepaymentSchedules.id == id))

    repayment_schedules_one = query.first()

    repayment_schedules_one = (
        (
            repayment_schedules_one.to_dict()
            if hasattr(repayment_schedules_one, "to_dict")
            else vars(repayment_schedules_one)
        )
        if repayment_schedules_one
        else repayment_schedules_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"repayment_schedules_one": repayment_schedules_one},
    }
    return res


async def post_repayment_schedules(
    request: Request,
    db: Session,
    raw_data: schemas.PostRepaymentSchedules,
):
    loan_application_id: Union[int, float] = raw_data.loan_application_id
    emi_amount: float = raw_data.emi_amount
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    is_paid: Union[int, float] = raw_data.is_paid
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "is_paid": is_paid,
        "emi_amount": emi_amount,
        "due_date_dt": due_date_dt,
        "created_at_dt": created_at_dt,
        "loan_application_id": loan_application_id,
    }
    new_repayment_schedules = models.RepaymentSchedules(**record_to_be_added)
    db.add(new_repayment_schedules)
    db.commit()
    db.refresh(new_repayment_schedules)
    repayment_schedules_inserted_record = new_repayment_schedules.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "repayment_schedules_inserted_record": repayment_schedules_inserted_record
        },
    }
    return res


async def get_loan_applications(
    request: Request,
    db: Session,
):

    query = db.query(models.LoanApplications)

    loan_applications_all = query.all()
    loan_applications_all = (
        [new_data.to_dict() for new_data in loan_applications_all]
        if loan_applications_all
        else loan_applications_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_applications_all": loan_applications_all},
    }
    return res


async def get_documents(
    request: Request,
    db: Session,
):

    query = db.query(models.Documents)

    documents_all = query.all()
    documents_all = (
        [new_data.to_dict() for new_data in documents_all]
        if documents_all
        else documents_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_all": documents_all},
    }
    return res


async def put_repayment_schedules_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutRepaymentSchedulesId,
):
    id: str = raw_data.id
    loan_application_id: Union[int, float] = raw_data.loan_application_id
    emi_amount: float = raw_data.emi_amount
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    is_paid: Union[int, float] = raw_data.is_paid
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.RepaymentSchedules)
    query = query.filter(and_(models.RepaymentSchedules.id == id))
    repayment_schedules_edited_record = query.first()

    if repayment_schedules_edited_record:
        for key, value in {
            "id": id,
            "is_paid": is_paid,
            "emi_amount": emi_amount,
            "due_date_dt": due_date_dt,
            "created_at_dt": created_at_dt,
            "loan_application_id": loan_application_id,
        }.items():
            setattr(repayment_schedules_edited_record, key, value)

        db.commit()

        db.refresh(repayment_schedules_edited_record)

        repayment_schedules_edited_record = (
            repayment_schedules_edited_record.to_dict()
            if hasattr(repayment_schedules_edited_record, "to_dict")
            else vars(repayment_schedules_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "repayment_schedules_edited_record": repayment_schedules_edited_record
        },
    }
    return res


async def get_loan_applications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LoanApplications)
    query = query.filter(and_(models.LoanApplications.id == id))

    loan_applications_one = query.first()

    loan_applications_one = (
        (
            loan_applications_one.to_dict()
            if hasattr(loan_applications_one, "to_dict")
            else vars(loan_applications_one)
        )
        if loan_applications_one
        else loan_applications_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_applications_one": loan_applications_one},
    }
    return res


async def post_loan_applications(
    request: Request,
    db: Session,
    raw_data: schemas.PostLoanApplications,
):
    user_id: Union[int, float] = raw_data.user_id
    loan_amount: float = raw_data.loan_amount
    loan_purpose: str = raw_data.loan_purpose
    tenure_months: Union[int, float] = raw_data.tenure_months
    interest_rate: float = raw_data.interest_rate
    status: str = raw_data.status
    reviewed_by: Union[int, float] = raw_data.reviewed_by
    decision_notes: str = raw_data.decision_notes
    applied_at_dt: str = convert_to_datetime(raw_data.applied_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "status": status,
        "user_id": user_id,
        "loan_amount": loan_amount,
        "reviewed_by": reviewed_by,
        "loan_purpose": loan_purpose,
        "applied_at_dt": applied_at_dt,
        "created_at_dt": created_at_dt,
        "interest_rate": interest_rate,
        "tenure_months": tenure_months,
        "updated_at_dt": updated_at_dt,
        "decision_notes": decision_notes,
    }
    new_loan_applications = models.LoanApplications(**record_to_be_added)
    db.add(new_loan_applications)
    db.commit()
    db.refresh(new_loan_applications)
    loan_applications_inserted_record = new_loan_applications.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "loan_applications_inserted_record": loan_applications_inserted_record
        },
    }
    return res


async def get_documents_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Documents)
    query = query.filter(and_(models.Documents.id == id))

    documents_one = query.first()

    documents_one = (
        (
            documents_one.to_dict()
            if hasattr(documents_one, "to_dict")
            else vars(documents_one)
        )
        if documents_one
        else documents_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_one": documents_one},
    }
    return res


async def post_documents(
    request: Request,
    db: Session,
    raw_data: schemas.PostDocuments,
):
    user_id: Union[int, float] = raw_data.user_id
    document_type: str = raw_data.document_type
    file_url: str = raw_data.file_url
    verification_status: str = raw_data.verification_status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "file_url": file_url,
        "created_at_dt": created_at_dt,
        "document_type": document_type,
        "verification_status": verification_status,
    }
    new_documents = models.Documents(**record_to_be_added)
    db.add(new_documents)
    db.commit()
    db.refresh(new_documents)
    documents_inserted_record = new_documents.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_inserted_record": documents_inserted_record},
    }
    return res


async def put_documents_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDocumentsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    document_type: str = raw_data.document_type
    file_url: str = raw_data.file_url
    verification_status: str = raw_data.verification_status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Documents)
    query = query.filter(and_(models.Documents.id == id))
    documents_edited_record = query.first()

    if documents_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "file_url": file_url,
            "created_at_dt": created_at_dt,
            "document_type": document_type,
            "verification_status": verification_status,
        }.items():
            setattr(documents_edited_record, key, value)

        db.commit()

        db.refresh(documents_edited_record)

        documents_edited_record = (
            documents_edited_record.to_dict()
            if hasattr(documents_edited_record, "to_dict")
            else vars(documents_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_edited_record": documents_edited_record},
    }
    return res


async def delete_documents_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Documents)
    query = query.filter(and_(models.Documents.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        documents_deleted = record_to_delete.to_dict()
    else:
        documents_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_deleted": documents_deleted},
    }
    return res


async def delete_repayment_schedules_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.RepaymentSchedules)
    query = query.filter(and_(models.RepaymentSchedules.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        repayment_schedules_deleted = record_to_delete.to_dict()
    else:
        repayment_schedules_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"repayment_schedules_deleted": repayment_schedules_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJwYW5kZXlhcnVuZ2dqQGdtYWlsLmNvbSIsICJ1c2VyX2lkIjogIjRiZTQ1NGE2ZWNmYTRiZjNhZjllNDBhNjI2OWE4OGE2IiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMDEiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogIkFydW4gS3VtYXJwYW5kZXkiLCAic2lnbnVwX3F1ZXN0aW9uIjogMCwgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODIzMDE4MjEsICJleHBpcnlfdGltZSI6IDE3ODIzMDE4MjF9wOzWNyH5NNZaqDBEpwEm-7nV0nDXwtlSxeDzVR54JhUvEAXNRF49DVpSR_A2iONJtQcCpFalS-6p-onG0i35BA",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_caa7de985d5047c0936d028cf4e0f9c7",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_loan_notifications(
    request: Request,
    db: Session,
):

    query = db.query(models.LoanNotifications)

    loan_notifications_all = query.all()
    loan_notifications_all = (
        [new_data.to_dict() for new_data in loan_notifications_all]
        if loan_notifications_all
        else loan_notifications_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_notifications_all": loan_notifications_all},
    }
    return res


async def get_loan_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LoanNotifications)
    query = query.filter(and_(models.LoanNotifications.id == id))

    loan_notifications_one = query.first()

    loan_notifications_one = (
        (
            loan_notifications_one.to_dict()
            if hasattr(loan_notifications_one, "to_dict")
            else vars(loan_notifications_one)
        )
        if loan_notifications_one
        else loan_notifications_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_notifications_one": loan_notifications_one},
    }
    return res


async def post_loan_notifications(
    request: Request,
    db: Session,
    raw_data: schemas.PostLoanNotifications,
):
    user_id: Union[int, float] = raw_data.user_id
    message: str = raw_data.message
    notification_type: str = raw_data.notification_type
    is_read: Union[int, float] = raw_data.is_read
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "is_read": is_read,
        "message": message,
        "user_id": user_id,
        "sent_at_dt": sent_at_dt,
        "created_at_dt": created_at_dt,
        "notification_type": notification_type,
    }
    new_loan_notifications = models.LoanNotifications(**record_to_be_added)
    db.add(new_loan_notifications)
    db.commit()
    db.refresh(new_loan_notifications)
    loan_notifications_inserted_record = new_loan_notifications.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "loan_notifications_inserted_record": loan_notifications_inserted_record
        },
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """t-fVVwz0t2mzUVh0WzdzcJc4KPpuyXI5UAGXX5bfZig="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.Profiles)

    profiles_all = query.all()
    profiles_all = (
        [new_data.to_dict() for new_data in profiles_all]
        if profiles_all
        else profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_all": profiles_all},
    }
    return res


async def get_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    profiles_one = query.first()

    profiles_one = (
        (
            profiles_one.to_dict()
            if hasattr(profiles_one, "to_dict")
            else vars(profiles_one)
        )
        if profiles_one
        else profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_one": profiles_one},
    }
    return res


async def post_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    full_name: str = raw_data.full_name
    phone: str = raw_data.phone
    kyc_status: str = raw_data.kyc_status
    role: str = raw_data.role
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "role": role,
        "phone": phone,
        "user_id": user_id,
        "full_name": full_name,
        "kyc_status": kyc_status,
        "created_at_dt": created_at_dt,
    }
    new_profiles = models.Profiles(**record_to_be_added)
    db.add(new_profiles)
    db.commit()
    db.refresh(new_profiles)
    profiles_inserted_record = new_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_inserted_record": profiles_inserted_record},
    }
    return res


async def put_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    full_name: str = raw_data.full_name
    phone: str = raw_data.phone
    kyc_status: str = raw_data.kyc_status
    role: str = raw_data.role
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))
    profiles_edited_record = query.first()

    if profiles_edited_record:
        for key, value in {
            "id": id,
            "role": role,
            "phone": phone,
            "user_id": user_id,
            "full_name": full_name,
            "kyc_status": kyc_status,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(profiles_edited_record, key, value)

        db.commit()

        db.refresh(profiles_edited_record)

        profiles_edited_record = (
            profiles_edited_record.to_dict()
            if hasattr(profiles_edited_record, "to_dict")
            else vars(profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_edited_record": profiles_edited_record},
    }
    return res


async def put_loan_notifications_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutLoanNotificationsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    message: str = raw_data.message
    notification_type: str = raw_data.notification_type
    is_read: Union[int, float] = raw_data.is_read
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.LoanNotifications)
    query = query.filter(and_(models.LoanNotifications.id == id))
    loan_notifications_edited_record = query.first()

    if loan_notifications_edited_record:
        for key, value in {
            "id": id,
            "is_read": is_read,
            "message": message,
            "user_id": user_id,
            "sent_at_dt": sent_at_dt,
            "created_at_dt": created_at_dt,
            "notification_type": notification_type,
        }.items():
            setattr(loan_notifications_edited_record, key, value)

        db.commit()

        db.refresh(loan_notifications_edited_record)

        loan_notifications_edited_record = (
            loan_notifications_edited_record.to_dict()
            if hasattr(loan_notifications_edited_record, "to_dict")
            else vars(loan_notifications_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_notifications_edited_record": loan_notifications_edited_record},
    }
    return res


async def delete_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        profiles_deleted = record_to_delete.to_dict()
    else:
        profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_deleted": profiles_deleted},
    }
    return res


async def delete_loan_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.LoanNotifications)
    query = query.filter(and_(models.LoanNotifications.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        loan_notifications_deleted = record_to_delete.to_dict()
    else:
        loan_notifications_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"loan_notifications_deleted": loan_notifications_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """t-fVVwz0t2mzUVh0WzdzcJc4KPpuyXI5UAGXX5bfZig="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
