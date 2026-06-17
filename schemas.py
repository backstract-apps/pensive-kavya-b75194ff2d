from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Documents(BaseModel):
    user_id: Optional[Union[int, float]]=None
    document_type: Optional[str]=None
    file_url: Optional[str]=None
    verification_status: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadDocuments(BaseModel):
    user_id: Optional[Union[int, float]]=None
    document_type: Optional[str]=None
    file_url: Optional[str]=None
    verification_status: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class LoanApplications(BaseModel):
    user_id: Optional[Union[int, float]]=None
    loan_amount: Optional[float]=None
    loan_purpose: Optional[str]=None
    tenure_months: Optional[Union[int, float]]=None
    interest_rate: Optional[float]=None
    status: Optional[str]=None
    reviewed_by: Optional[Union[int, float]]=None
    decision_notes: Optional[str]=None
    applied_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadLoanApplications(BaseModel):
    user_id: Optional[Union[int, float]]=None
    loan_amount: Optional[float]=None
    loan_purpose: Optional[str]=None
    tenure_months: Optional[Union[int, float]]=None
    interest_rate: Optional[float]=None
    status: Optional[str]=None
    reviewed_by: Optional[Union[int, float]]=None
    decision_notes: Optional[str]=None
    applied_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class LoanNotifications(BaseModel):
    user_id: Optional[Union[int, float]]=None
    message: Optional[str]=None
    notification_type: Optional[str]=None
    is_read: Optional[Union[int, float]]=None
    sent_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadLoanNotifications(BaseModel):
    user_id: Optional[Union[int, float]]=None
    message: Optional[str]=None
    notification_type: Optional[str]=None
    is_read: Optional[Union[int, float]]=None
    sent_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class LoanPayments(BaseModel):
    schedule_id: Optional[Union[int, float]]=None
    amount: Optional[float]=None
    payment_date_dt: Optional[Any]=None
    status: Optional[str]=None
    transaction_id: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadLoanPayments(BaseModel):
    schedule_id: Optional[Union[int, float]]=None
    amount: Optional[float]=None
    payment_date_dt: Optional[Any]=None
    status: Optional[str]=None
    transaction_id: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Profiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    full_name: Optional[str]=None
    phone: Optional[str]=None
    kyc_status: Optional[str]=None
    role: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    full_name: Optional[str]=None
    phone: Optional[str]=None
    kyc_status: Optional[str]=None
    role: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class RepaymentSchedules(BaseModel):
    loan_application_id: Optional[Union[int, float]]=None
    emi_amount: Optional[float]=None
    due_date_dt: Optional[Any]=None
    is_paid: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadRepaymentSchedules(BaseModel):
    loan_application_id: Optional[Union[int, float]]=None
    emi_amount: Optional[float]=None
    due_date_dt: Optional[Any]=None
    is_paid: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PutLoanApplicationsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    loan_amount: Optional[Any]=None
    loan_purpose: Optional[str]=None
    tenure_months: Optional[int]=None
    interest_rate: Optional[Any]=None
    status: Optional[str]=None
    reviewed_by: Optional[int]=None
    decision_notes: Optional[str]=None
    applied_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostLoanPayments(BaseModel):
    schedule_id: Optional[int]=None
    amount: Optional[Any]=None
    payment_date_dt: Optional[str]=None
    status: Optional[str]=None
    transaction_id: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutLoanPaymentsId(BaseModel):
    id: str = Field(..., max_length=100)
    schedule_id: Optional[int]=None
    amount: Optional[Any]=None
    payment_date_dt: Optional[str]=None
    status: Optional[str]=None
    transaction_id: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostRepaymentSchedules(BaseModel):
    loan_application_id: Optional[int]=None
    emi_amount: Optional[Any]=None
    due_date_dt: Optional[str]=None
    is_paid: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutRepaymentSchedulesId(BaseModel):
    id: str = Field(..., max_length=100)
    loan_application_id: Optional[int]=None
    emi_amount: Optional[Any]=None
    due_date_dt: Optional[str]=None
    is_paid: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostLoanApplications(BaseModel):
    user_id: Optional[Union[int, float]]=None
    loan_amount: Optional[Any]=None
    loan_purpose: Optional[str]=None
    tenure_months: Optional[Union[int, float]]=None
    interest_rate: Optional[Any]=None
    status: Optional[str]=None
    reviewed_by: Optional[Union[int, float]]=None
    decision_notes: Optional[str]=None
    applied_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDocuments(BaseModel):
    user_id: Optional[Union[int, float]]=None
    document_type: Optional[str]=None
    file_url: Optional[str]=None
    verification_status: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDocumentsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    document_type: Optional[str]=None
    file_url: Optional[str]=None
    verification_status: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostLoanNotifications(BaseModel):
    user_id: Optional[Union[int, float]]=None
    message: Optional[str]=None
    notification_type: Optional[str]=None
    is_read: Optional[Union[int, float]]=None
    sent_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    full_name: Optional[str]=None
    phone: Optional[str]=None
    kyc_status: Optional[str]=None
    role: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    full_name: Optional[str]=None
    phone: Optional[str]=None
    kyc_status: Optional[str]=None
    role: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutLoanNotificationsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    message: Optional[str]=None
    notification_type: Optional[str]=None
    is_read: Optional[Union[int, float]]=None
    sent_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class DeleteLoanPaymentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_loan_payments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteLoanApplicationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_loan_applications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetLoanPaymentsIdQueryParams(BaseModel):
    """Query parameter validation for get_loan_payments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetRepaymentSchedulesIdQueryParams(BaseModel):
    """Query parameter validation for get_repayment_schedules_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetLoanApplicationsIdQueryParams(BaseModel):
    """Query parameter validation for get_loan_applications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDocumentsIdQueryParams(BaseModel):
    """Query parameter validation for get_documents_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDocumentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_documents_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteRepaymentSchedulesIdQueryParams(BaseModel):
    """Query parameter validation for delete_repayment_schedules_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetLoanNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for get_loan_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteLoanNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_loan_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
