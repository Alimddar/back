import uuid

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.auth import role_required
from app.extensions import db
from app.models import (
    Announcement,
    AnnouncementRead,
    Event,
    Participant,
    ParticipantSkill,
    ScoreEntry,
    SupportTicket,
    Team,
    TeamMember,
    User,
)
from app.schemas.common import SkillCreateSchema, load_or_raise
from app.utils.api import err, ok
from app.utils.pagination import get_pagination_params, meta_from_paginated

student_bp = Blueprint("student", __name__, url_prefix="/api/student")


def _dt(value):
    return value.isoformat() if value else None


def _participant_payload(participant: Participant):
    return {
        "id": participant.id,
        "name": participant.name,
        "email": participant.email,
        "avatarColor": participant.avatar_color,
        "experience": participant.experience,
        "bio": participant.bio,
        "github": participant.github,
        "linkedin": participant.linkedin,
        "cvUrl": participant.cv_url,
        "cvUploadedAt": _dt(participant.cv_uploaded_at),
        "university": participant.university,
        "graduationYear": participant.graduation_year,
        "skills": [
            {
                "id": skill.id,
                "name": skill.name,
                "level": skill.level,
                "category": skill.category,
                "source": skill.source,
            }
            for skill in participant.skills
        ],
    }


def _resolve_participant_from_jwt():
    user_id = get_jwt_identity()
    user = db.session.get(User, user_id)
    if not user:
        return None
    return Participant.query.filter_by(user_id=user.id).first()


@student_bp.get("/profile")
@role_required("student")
def get_profile():
    participant = _resolve_participant_from_jwt()
    if not participant:
        return err("not_found", "Participant profile not found", 404)
    return ok({"participant": _participant_payload(participant)})


@student_bp.put("/profile")
@role_required("student")
def update_profile():
    participant = _resolve_participant_from_jwt()
    if not participant:
        return err("not_found", "Participant profile not found", 404)

    payload = request.get_json(silent=True) or {}
    allowed = ["bio", "github", "linkedin", "university", "graduationYear", "experience"]
    for key in allowed:
        if key not in payload:
            continue
        if key == "graduationYear":
            participant.graduation_year = payload[key]
        elif key == "experience":
            participant.experience = payload[key]
        elif key == "bio":
            participant.bio = payload[key]
        elif key == "github":
            participant.github = payload[key]
        elif key == "linkedin":
            participant.linkedin = payload[key]
        elif key == "university":
            participant.university = payload[key]

    db.session.commit()
    return jsonify({"participant": _participant_payload(participant)}), 200


@student_bp.post("/skills")
@role_required("student")
def add_skill():
    participant = _resolve_participant_from_jwt()
    if not participant:
        return jsonify({"error": "not_found", "message": "Participant profile not found"}), 404

    payload = load_or_raise(SkillCreateSchema(), request.get_json(silent=True) or {})

    skill = ParticipantSkill(
        participant_id=participant.id,
        name=payload["name"].strip(),
        level=payload["level"],
        category=payload["category"],
        source=payload.get("source", "manual"),
    )
    db.session.add(skill)
    db.session.commit()
    return ok({"skillId": skill.id}, 201)


@student_bp.delete("/skills/<int:skill_id>")
@role_required("student")
def delete_skill(skill_id: int):
    participant = _resolve_participant_from_jwt()
    if not participant:
        return err("not_found", "Participant profile not found", 404)

    skill = ParticipantSkill.query.filter_by(id=skill_id, participant_id=participant.id).first()
    if not skill:
        return jsonify({"error": "not_found", "message": "Skill not found"}), 404
    db.session.delete(skill)
    db.session.commit()
    return jsonify({"deleted": True}), 200


@student_bp.get("/team")
@role_required("student")
def my_team():
    participant = _resolve_participant_from_jwt()
    if not participant:
        return jsonify({"error": "not_found", "message": "Participant profile not found"}), 404

    membership = TeamMember.query.filter_by(participant_id=participant.id).first()
    if not membership:
        return jsonify({"team": None}), 200

    team = db.session.get(Team, membership.team_id)
    if not team:
        return jsonify({"team": None}), 200

    members = []
    for tm in team.members:
        p = tm.participant
        members.append(
            {
                "id": p.id,
                "name": p.name,
                "avatarColor": p.avatar_color,
                "role": tm.role,
                "skills": [{"name": s.name, "category": s.category, "level": s.level} for s in p.skills],
            }
        )

    return (
        jsonify(
            {
                "team": {
                    "id": team.id,
                    "name": team.name,
                    "status": team.status,
                    "eventId": team.event_id,
                    "eventType": team.event_type,
                    "captainId": team.captain_id,
                    "chemistryScore": team.chemistry_score,
                    "missingSkills": team.missing_skills_csv.split(",") if team.missing_skills_csv else [],
                    "projectName": team.project_name,
                    "repositoryUrl": team.repository_url,
                    "description": team.description,
                    "members": members,
                }
            }
        ),
        200,
    )


@student_bp.get("/events")
@role_required("student")
def list_events():
    status = request.args.get("status")
    query = Event.query
    if status:
        query = query.filter_by(status=status)
    events = query.order_by(Event.start_date.asc()).all()
    page, per_page = get_pagination_params(default_per_page=12)
    paged = query.order_by(Event.start_date.asc()).paginate(page=page, per_page=per_page, error_out=False)
    return ok(
        {
            "events": [
                {
                    "id": e.id,
                    "name": e.name,
                    "type": e.type,
                    "description": e.description,
                    "startDate": _dt(e.start_date),
                    "endDate": _dt(e.end_date),
                    "registrationDeadline": _dt(e.registration_deadline),
                    "status": e.status,
                    "location": e.location,
                    "prize": e.prize,
                    "coverColor": e.cover_color,
                    "teamCount": len(e.teams),
                    "participantCount": sum(len(t.members) for t in e.teams),
                }
                for e in paged.items
            ]
        },
        meta=meta_from_paginated(paged),
    )


@student_bp.get("/events/<event_id>")
@role_required("student")
def event_detail(event_id: str):
    participant = _resolve_participant_from_jwt()
    if not participant:
        return jsonify({"error": "not_found", "message": "Participant profile not found"}), 404

    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "not_found", "message": "Event not found"}), 404

    team_rows = []
    for t in event.teams:
        team_rows.append({"id": t.id, "name": t.name, "chemistryScore": t.chemistry_score, "status": t.status})

    membership = TeamMember.query.filter_by(participant_id=participant.id).first()
    my_team_id = membership.team_id if membership else None
    my_scores = []
    if my_team_id:
        entries = ScoreEntry.query.filter_by(event_id=event.id, team_id=my_team_id).all()
        for entry in entries:
            my_scores.append(
                {
                    "judgeId": entry.judge_id,
                    "technical": entry.technical,
                    "presentation": entry.presentation,
                    "innovation": entry.innovation,
                    "teamwork": entry.teamwork,
                    "submittedAt": _dt(entry.submitted_at),
                }
            )

    return jsonify({"event": {"id": event.id, "name": event.name, "status": event.status, "teams": team_rows, "myScores": my_scores}}), 200


@student_bp.get("/announcements")
@role_required("student")
def list_announcements():
    participant = _resolve_participant_from_jwt()
    if not participant:
        return jsonify({"error": "not_found", "message": "Participant profile not found"}), 404

    read_rows = AnnouncementRead.query.filter_by(participant_id=participant.id).all()
    read_set = {r.announcement_id for r in read_rows}

    announcements = (
        Announcement.query.filter(Announcement.target_role.in_(["all", "student"]))
        .order_by(Announcement.pinned.desc(), Announcement.created_at.desc())
        .all()
    )
    return (
        jsonify(
            {
                "announcements": [
                    {
                        "id": a.id,
                        "title": a.title,
                        "content": a.content,
                        "type": a.type,
                        "targetRole": a.target_role,
                        "pinned": a.pinned,
                        "createdAt": _dt(a.created_at),
                        "expiresAt": _dt(a.expires_at),
                        "isRead": a.id in read_set,
                    }
                    for a in announcements
                ],
                "unreadCount": sum(1 for a in announcements if a.id not in read_set),
            }
        ),
        200,
    )


@student_bp.post("/announcements/<announcement_id>/read")
@role_required("student")
def mark_announcement_read(announcement_id: str):
    participant = _resolve_participant_from_jwt()
    if not participant:
        return jsonify({"error": "not_found", "message": "Participant profile not found"}), 404

    announcement = db.session.get(Announcement, announcement_id)
    if not announcement:
        return jsonify({"error": "not_found", "message": "Announcement not found"}), 404

    exists = AnnouncementRead.query.filter_by(
        participant_id=participant.id,
        announcement_id=announcement.id,
    ).first()
    if not exists:
        db.session.add(AnnouncementRead(participant_id=participant.id, announcement_id=announcement.id))
        db.session.commit()
    return jsonify({"ok": True}), 200


@student_bp.post("/announcements/read-all")
@role_required("student")
def mark_all_read():
    participant = _resolve_participant_from_jwt()
    if not participant:
        return jsonify({"error": "not_found", "message": "Participant profile not found"}), 404

    announcements = Announcement.query.filter(Announcement.target_role.in_(["all", "student"])).all()
    existing = {
        r.announcement_id
        for r in AnnouncementRead.query.filter_by(participant_id=participant.id).all()
    }
    for ann in announcements:
        if ann.id not in existing:
            db.session.add(AnnouncementRead(participant_id=participant.id, announcement_id=ann.id))
    db.session.commit()
    return jsonify({"ok": True}), 200


@student_bp.get("/support-tickets")
@role_required("student")
def list_support_tickets():
    participant = _resolve_participant_from_jwt()
    if not participant:
        return jsonify({"error": "not_found", "message": "Participant profile not found"}), 404

    rows = SupportTicket.query.filter_by(user_id=participant.id).order_by(SupportTicket.created_at.desc()).all()
    return (
        jsonify(
            {
                "tickets": [
                    {
                        "id": t.id,
                        "subject": t.subject,
                        "message": t.message,
                        "status": t.status,
                        "response": t.response,
                        "createdAt": _dt(t.created_at),
                        "respondedAt": _dt(t.responded_at),
                    }
                    for t in rows
                ]
            }
        ),
        200,
    )


@student_bp.post("/support-tickets")
@role_required("student")
def create_support_ticket():
    participant = _resolve_participant_from_jwt()
    if not participant:
        return jsonify({"error": "not_found", "message": "Participant profile not found"}), 404

    payload = request.get_json(silent=True) or {}
    subject = payload.get("subject")
    message = payload.get("message")
    if not subject or not message:
        return jsonify({"error": "bad_request", "message": "subject and message are required"}), 400

    ticket = SupportTicket(
        id=str(uuid.uuid4()),
        user_id=participant.id,
        subject=subject,
        message=message,
        status="open",
    )
    db.session.add(ticket)
    db.session.commit()
    return jsonify({"id": ticket.id, "status": ticket.status}), 201
