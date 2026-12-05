from datetime import date, timedelta
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.ai.extractor import extract_document_payload, generate_synthetic_vehicle_pdf
from app.ai.rag_engine import compute_document_status
from app.config import get_settings
from app.database import get_db
from app.models import Reminder, User, Vehicle, VehicleDocument
from app.schemas import DocumentResponse, DocumentUpdateRequest, SampleDocGenerateRequest
from app.security import get_current_user, sanitize_filename, validate_upload_bytes
from app.services.analytics_service import track_event

router = APIRouter(prefix="/api/documents", tags=["Documents & OCR"])


def _to_doc_response(doc: VehicleDocument, vehicles_by_id: dict[str, Vehicle]) -> DocumentResponse:
    st, days = compute_document_status(doc.expiry_date)
    if doc.ocr_confidence < 0.55 and not doc.user_verified:
        st = "needs_review"
    veh = vehicles_by_id.get(doc.vehicle_id)
    vlabel = f"{veh.nickname} ({veh.registration_number})" if veh else "Vehicle"
    return DocumentResponse(
        id=doc.id,
        vehicle_id=doc.vehicle_id,
        vehicle_label=vlabel,
        doc_type=doc.doc_type,
        title=doc.title,
        original_filename=doc.original_filename,
        mime_type=doc.mime_type,
        file_size_bytes=doc.file_size_bytes,
        policy_or_cert_number=doc.policy_or_cert_number,
        provider_name=doc.provider_name,
        issue_date=doc.issue_date,
        expiry_date=doc.expiry_date,
        days_until_expiry=days,
        coverage_amount=doc.coverage_amount,
        extracted_fields=doc.extracted_fields or {},
        raw_ocr_text=doc.raw_ocr_text,
        ocr_confidence=doc.ocr_confidence,
        extraction_engine=doc.extraction_engine,
        user_verified=doc.user_verified,
        status=st,
        is_synthetic=doc.is_synthetic,
        created_at=doc.created_at,
    )


def _create_renewal_reminder_if_applicable(
    db: Session,
    user: User,
    vehicle: Vehicle,
    doc: VehicleDocument,
) -> Reminder | None:
    if not doc.expiry_date or doc.doc_type not in ("insurance", "puc", "rc", "warranty"):
        return None
    lead_days = 15 if doc.doc_type == "insurance" else 7
    due = max(date.today() + timedelta(days=1), doc.expiry_date - timedelta(days=lead_days))
    cat = (
        "insurance_renewal"
        if doc.doc_type == "insurance"
        else "puc_renewal"
        if doc.doc_type == "puc"
        else "registration"
    )
    days_left = (doc.expiry_date - date.today()).days
    priority = "critical" if days_left <= 7 else "high" if days_left <= 30 else "medium"
    rem = Reminder(
        user_id=user.id,
        vehicle_id=vehicle.id,
        document_id=doc.id,
        title=f"Renew {doc.doc_type.upper()} — {vehicle.nickname} ({vehicle.registration_number})",
        description=(
            f"Auto-scheduled from OCR extraction of '{doc.original_filename}'. "
            f"Policy/Cert: {doc.policy_or_cert_number or 'See doc'} | Expires: {doc.expiry_date.isoformat()}."
        ),
        category=cat,
        due_date=due,
        recurrence="annual",
        priority=priority,
        status="pending",
        source="document_ocr",
        ai_rationale=f"OCR detected expiry date {doc.expiry_date.isoformat()} with {int(doc.ocr_confidence * 100)}% confidence.",
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    track_event(
        db,
        user_id=user.id,
        event_name="reminder_generated",
        persona=user.persona,
        vehicle_id=vehicle.id,
        properties={"source": "document_ocr", "doc_type": doc.doc_type},
    )
    return rem


@router.get("", response_model=list[DocumentResponse])
def list_documents(
    vehicle_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicles = db.query(Vehicle).filter(Vehicle.user_id == current_user.id).all()
    vmap = {v.id: v for v in vehicles}
    q = db.query(VehicleDocument).filter(VehicleDocument.user_id == current_user.id)
    if vehicle_id:
        q = q.filter(VehicleDocument.vehicle_id == vehicle_id)
    docs = q.order_by(VehicleDocument.created_at.desc()).all()
    return [_to_doc_response(d, vmap) for d in docs]


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    vehicle_id: str = Form(...),
    doc_type: str | None = Form(default=None),
    auto_create_reminder: bool = Form(default=True),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehicle = (
        db.query(Vehicle)
        .filter(Vehicle.id == vehicle_id, Vehicle.user_id == current_user.id)
        .first()
    )
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    content = await file.read()
    stored_filename, mime_type = validate_upload_bytes(file, content)
    orig_name = sanitize_filename(file.filename or stored_filename)

    settings = get_settings()
    file_path = settings.resolved_upload_dir / stored_filename
    file_path.write_bytes(content)

    extracted = extract_document_payload(
        content=content,
        filename=orig_name,
        mime_type=mime_type,
        doc_type_hint=doc_type,
    )
    st, _ = compute_document_status(extracted["expiry_date"])

    doc = VehicleDocument(
        user_id=current_user.id,
        vehicle_id=vehicle.id,
        doc_type=extracted["doc_type"],
        title=extracted["title"],
        original_filename=orig_name,
        stored_filename=stored_filename,
        mime_type=mime_type,
        file_size_bytes=len(content),
        policy_or_cert_number=extracted["policy_or_cert_number"],
        provider_name=extracted["provider_name"],
        issue_date=extracted["issue_date"],
        expiry_date=extracted["expiry_date"],
        coverage_amount=extracted["coverage_amount"],
        extracted_fields=extracted["extracted_fields"],
        raw_ocr_text=extracted["raw_ocr_text"],
        ocr_confidence=extracted["ocr_confidence"],
        extraction_engine=extracted["extraction_engine"],
        user_verified=False,
        status=st,
        is_synthetic=False,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    track_event(
        db,
        user_id=current_user.id,
        event_name="document_uploaded",
        persona=current_user.persona,
        vehicle_id=vehicle.id,
        properties={"doc_type": doc.doc_type, "ocr_confidence": doc.ocr_confidence},
    )

    if auto_create_reminder:
        _create_renewal_reminder_if_applicable(db, current_user, vehicle, doc)

    return _to_doc_response(doc, {vehicle.id: vehicle})


@router.post("/generate-sample", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def generate_and_extract_sample_document(
    payload: SampleDocGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generates a watermarked synthetic PDF, runs real OCR extraction on it, and saves it."""
    vehicle = (
        db.query(Vehicle)
        .filter(Vehicle.id == payload.vehicle_id, Vehicle.user_id == current_user.id)
        .first()
    )
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found.")

    pdf_bytes, orig_name = generate_synthetic_vehicle_pdf(
        doc_type=payload.doc_type,
        vehicle_reg=vehicle.registration_number,
        vehicle_name=f"{vehicle.year} {vehicle.make} {vehicle.model} {vehicle.variant}".strip(),
        owner_name=current_user.full_name,
    )
    import uuid

    stored_name = f"{uuid.uuid4().hex}.pdf"
    settings = get_settings()
    (settings.resolved_upload_dir / stored_name).write_bytes(pdf_bytes)

    extracted = extract_document_payload(
        content=pdf_bytes,
        filename=orig_name,
        mime_type="application/pdf",
        doc_type_hint=payload.doc_type,
    )
    st, _ = compute_document_status(extracted["expiry_date"])

    doc = VehicleDocument(
        user_id=current_user.id,
        vehicle_id=vehicle.id,
        doc_type=extracted["doc_type"],
        title=extracted["title"],
        original_filename=orig_name,
        stored_filename=stored_name,
        mime_type="application/pdf",
        file_size_bytes=len(pdf_bytes),
        policy_or_cert_number=extracted["policy_or_cert_number"],
        provider_name=extracted["provider_name"],
        issue_date=extracted["issue_date"],
        expiry_date=extracted["expiry_date"],
        coverage_amount=extracted["coverage_amount"],
        extracted_fields=extracted["extracted_fields"],
        raw_ocr_text=extracted["raw_ocr_text"],
        ocr_confidence=extracted["ocr_confidence"],
        extraction_engine=extracted["extraction_engine"],
        user_verified=False,
        status=st,
        is_synthetic=True,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    track_event(
        db,
        user_id=current_user.id,
        event_name="document_uploaded",
        persona=current_user.persona,
        vehicle_id=vehicle.id,
        properties={"doc_type": doc.doc_type, "sample_generated": True},
    )
    _create_renewal_reminder_if_applicable(db, current_user, vehicle, doc)
    return _to_doc_response(doc, {vehicle.id: vehicle})


@router.patch("/{doc_id}", response_model=DocumentResponse)
def update_document_fields(
    doc_id: str,
    payload: DocumentUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(VehicleDocument)
        .filter(VehicleDocument.id == doc_id, VehicleDocument.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(doc, field, val)

    st, _ = compute_document_status(doc.expiry_date)
    doc.status = st
    db.add(doc)
    db.commit()
    db.refresh(doc)

    veh = db.query(Vehicle).filter(Vehicle.id == doc.vehicle_id).first()
    return _to_doc_response(doc, {veh.id: veh} if veh else {})


@router.get("/{doc_id}/file")
def download_document_file(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(VehicleDocument)
        .filter(VehicleDocument.id == doc_id, VehicleDocument.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    settings = get_settings()
    path = (settings.resolved_upload_dir / doc.stored_filename).resolve()
    if not str(path).startswith(str(settings.resolved_upload_dir.resolve())) or not path.exists():
        raise HTTPException(status_code=404, detail="Stored document file not found on disk.")
    return FileResponse(path=str(path), media_type=doc.mime_type, filename=doc.original_filename)


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(VehicleDocument)
        .filter(VehicleDocument.id == doc_id, VehicleDocument.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    settings = get_settings()
    path = settings.resolved_upload_dir / doc.stored_filename
    if path.exists():
        try:
            path.unlink()
        except OSError:
            pass
    db.delete(doc)
    db.commit()
