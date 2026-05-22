import random
import uuid
from datetime import timedelta

from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import (
    Announcement,
    AnnouncementRead,
    Event,
    Judge,
    JudgeEventAssignment,
    JudgePermission,
    Participant,
    ParticipantSkill,
    ScoreEntry,
    SupportTicket,
    Team,
    TeamMember,
    User,
)
from app.utils.time import utcnow

SKILL_LEVELS = ["beginner", "intermediate", "advanced", "expert"]
SKILL_CATEGORIES = ["frontend", "backend", "ml", "security", "devops", "design", "mobile", "other"]
EVENT_TYPES = ["hackathon", "ctf", "ideasprint", "buildathon"]


def _uid() -> str:
    return str(uuid.uuid4())


def register_seed_commands(app):
    @app.cli.command("seed")
    def seed_database():
        rnd = random.Random(42)
        now = utcnow()

        db.session.query(AnnouncementRead).delete()
        db.session.query(Announcement).delete()
        db.session.query(ScoreEntry).delete()
        db.session.query(JudgePermission).delete()
        db.session.query(JudgeEventAssignment).delete()
        db.session.query(Judge).delete()
        db.session.query(TeamMember).delete()
        db.session.query(Team).delete()
        db.session.query(ParticipantSkill).delete()
        db.session.query(SupportTicket).delete()
        db.session.query(Participant).delete()
        db.session.query(Event).delete()
        db.session.query(User).delete()
        db.session.commit()

        admin_user = User(
            id=_uid(),
            name="Admin User",
            email="admin@teamforge.az",
            password_hash=generate_password_hash("password"),
            role="admin",
            avatar_color="cyan",
        )
        db.session.add(admin_user)

        participant_names = [
            "Ayla Mammadova",
            "Rauf Hasanli",
            "Nigar Aliyeva",
            "Tural Karimov",
            "Leyla Guliyeva",
            "Fidan Ahmadli",
            "Murad Asgarov",
            "Sevinc Ismayilova",
            "Elvin Jafarov",
            "Narmina Rustamova",
            "Orhan Mammadli",
            "Zulfiyya Bayramova",
            "Kamran Huseynov",
            "Aysel Safarli",
            "Samir Taghiyev",
            "Laman Valiyeva",
            "Rashad Ibrahimov",
            "Amina Suleymanli",
            "Emin Aliyev",
            "Gunel Abbasova",
            "Farid Rahimov",
            "Ilkin Muradov",
            "Shahla Mammadova",
            "Nihad Alizada",
        ]
        universities = ["ADA University", "BHOS", "BSU", "UNEC", "Khazar"]
        experience_pool = [0, 1, 1, 0, 1, 0, 2, 2, 3, 1, 2, 3, 3, 4, 5, 4, 5, 6, 7, 5, 4, 2, 3, 1]

        skill_templates = [
            ("React", "frontend"),
            ("TypeScript", "frontend"),
            ("Python", "backend"),
            ("Flask", "backend"),
            ("Node.js", "backend"),
            ("TensorFlow", "ml"),
            ("PyTorch", "ml"),
            ("Kali Linux", "security"),
            ("Docker", "devops"),
            ("Figma", "design"),
            ("Kotlin", "mobile"),
            ("Swift", "mobile"),
        ]

        participants = []
        for idx, name in enumerate(participant_names):
            first_name = name.split()[0].lower()
            user = User(
                id=_uid(),
                name=name,
                email=f"student{idx + 1}@teamforge.az",
                password_hash=generate_password_hash("password"),
                role="student",
                avatar_color=rnd.choice(["violet", "indigo", "emerald", "amber", "rose"]),
            )
            db.session.add(user)

            participant = Participant(
                id=_uid(),
                user_id=user.id,
                name=name,
                email=user.email,
                avatar_color=user.avatar_color,
                experience=experience_pool[idx],
                bio=f"{name} is a motivated engineering student focused on collaborative hackathon delivery.",
                github=f"https://github.com/{first_name}{idx + 1}",
                linkedin=f"https://linkedin.com/in/{first_name}{idx + 1}",
                cv_url=f"https://files.teamforge.ai/cv/{first_name}_{idx + 1}.pdf",
                cv_uploaded_at=now - timedelta(days=rnd.randint(5, 240)),
                university=rnd.choice(universities),
                graduation_year=2026 + (idx % 4),
            )
            participants.append(participant)
            db.session.add(participant)

            chosen = rnd.sample(skill_templates, 4)
            for skill_name, skill_category in chosen:
                db.session.add(
                    ParticipantSkill(
                        participant_id=participant.id,
                        name=skill_name,
                        category=skill_category,
                        level=rnd.choice(SKILL_LEVELS),
                        source="manual" if rnd.random() > 0.35 else "cv",
                    )
                )

        events_data = [
            ("Baku Tech Hackathon 2024", "hackathon", "completed", now - timedelta(days=300), now - timedelta(days=298)),
            ("CyberSec CTF Spring", "ctf", "completed", now - timedelta(days=220), now - timedelta(days=218)),
            ("AI Innovation Sprint 2025", "ideasprint", "ongoing", now - timedelta(days=2), now + timedelta(days=1)),
            ("Buildathon Summer 2025", "buildathon", "upcoming", now + timedelta(days=35), now + timedelta(days=38)),
            ("Mobile Dev Challenge", "hackathon", "upcoming", now + timedelta(days=55), now + timedelta(days=58)),
        ]

        events = []
        for idx, (name, event_type, status, start, end) in enumerate(events_data):
            event = Event(
                id=_uid(),
                name=name,
                type=event_type,
                description=f"{name} focuses on innovation and execution across cross-functional student teams.",
                start_date=start,
                end_date=end,
                registration_deadline=start - timedelta(days=10),
                location=rnd.choice(["Baku", "Ganja", "Sumgait"]),
                status=status,
                prize=rnd.choice(["5000 AZN", "8000 AZN", "10000 USD"]),
                cover_color=rnd.choice(
                    ["from-violet-500 to-indigo-600", "from-cyan-500 to-teal-600", "from-emerald-500 to-green-600"]
                ),
                max_team_size=rnd.randint(4, 6),
                max_participants=rnd.choice([80, 100, 120]),
                team_building_method=rnd.choice(["manual", "ai_assisted", "open_registration"]),
            )
            events.append(event)
            db.session.add(event)

        team_names = [
            "Binary Wolves",
            "Null Pointers",
            "Stack Overflow",
            "Git Blame",
            "404 Found",
            "Recursive Dreams",
            "Quantum Baku",
            "Code Nomads",
        ]
        chemistry_scores = [85, 81, 74, 68, 63, 57, 49, 52]
        statuses = ["completed", "completed", "completed", "completed", "completed", "completed", "active", "active"]
        team_events = [events[0], events[0], events[1], events[1], events[0], events[1], events[2], events[2]]

        teams = []
        available_members = participants.copy()
        rnd.shuffle(available_members)
        for idx, team_name in enumerate(team_names):
            members = available_members[idx * 3 : idx * 3 + 3]
            captain = members[0]
            team = Team(
                id=_uid(),
                name=team_name,
                captain_id=captain.id,
                event_id=team_events[idx].id,
                event_type=team_events[idx].type,
                status=statuses[idx],
                chemistry_score=chemistry_scores[idx],
                missing_skills_csv=rnd.choice(["ml,security", "devops", "design,mobile", "backend"]),
                description=f"{team_name} working on practical event challenges.",
                repository_url=f"https://github.com/teamforge/{team_name.lower().replace(' ', '-')}",
                project_name=f"{team_name} Project",
            )
            db.session.add(team)
            teams.append(team)

            for m_idx, member in enumerate(members):
                db.session.add(
                    TeamMember(
                        team_id=team.id,
                        participant_id=member.id,
                        role="captain" if m_idx == 0 else "member",
                    )
                )

        judges_spec = [
            ("Dr. Elchin Nabiyev", "all", {"technical": 25, "presentation": 25, "innovation": 25, "teamwork": 25}),
            ("Aynur Rahimova", "tech_innov", {"technical": 50, "innovation": 50}),
            ("Kamal Ismayilov", "present_team", {"presentation": 30, "teamwork": 30}),
            ("Prof. Ilham M.", "balanced", {"technical": 30, "presentation": 20, "innovation": 25, "teamwork": 25}),
            ("Nigar S.", "product", {"presentation": 40, "innovation": 35}),
            ("Rashad T.", "delivery", {"technical": 40, "teamwork": 35}),
        ]

        judges = []
        judge_permissions_map = {}
        for idx, (name, _tag, permissions) in enumerate(judges_spec):
            judge = Judge(
                id=_uid(),
                name=name,
                email=f"judge{idx + 1}@teamforge.az",
                avatar_color=rnd.choice(["cyan", "sky", "teal"]),
                specialization=rnd.choice(["Industry Expert", "Academic", "Alumni", "Guest"]),
                bio=f"{name} evaluates teams on delivery quality and innovation potential.",
                total_reviews=0,
            )
            db.session.add(judge)
            judges.append(judge)
            judge_permissions_map[judge.id] = permissions

            for criterion, max_points in permissions.items():
                db.session.add(
                    JudgePermission(
                        judge_id=judge.id,
                        criterion=criterion,
                        max_points=max_points,
                    )
                )

            assigned_events = rnd.sample(events, rnd.randint(1, 3))
            for event in assigned_events:
                db.session.add(JudgeEventAssignment(judge_id=judge.id, event_id=event.id))

        completed_teams = [team for team in teams if team.status == "completed"]
        for team in completed_teams:
            selected_judges = rnd.sample(judges, 3)
            for judge in selected_judges:
                perms = judge_permissions_map[judge.id]

                def score_for(criterion):
                    if criterion not in perms:
                        return None
                    return rnd.randint(int(perms[criterion] * 0.55), perms[criterion])

                entry = ScoreEntry(
                    judge_id=judge.id,
                    team_id=team.id,
                    event_id=team.event_id,
                    technical=score_for("technical"),
                    presentation=score_for("presentation"),
                    innovation=score_for("innovation"),
                    teamwork=score_for("teamwork"),
                    comment="Solid execution with clear opportunities for tighter scope management.",
                    submitted_at=now - timedelta(days=rnd.randint(50, 250)),
                )
                db.session.add(entry)
                judge.total_reviews += 1

        announcement_specs = [
            ("Platform Maintenance", "Urgent maintenance tonight at 23:00.", "urgent", "all", True),
            ("Final Submission Policy", "Late submissions will not be accepted.", "urgent", "student", True),
            ("AI Sprint Checkpoint", "Mid-event checkpoint starts in two hours.", "event", "student", False),
            ("Judge Briefing", "Judge rubric update has been published.", "event", "admin", False),
            ("New Event Open", "Buildathon Summer 2025 registration is now open.", "event", "all", False),
            ("Welcome Note", "Welcome to TeamForge AI platform.", "general", "all", False),
            ("Monthly Update", "System improvements deployed this month.", "general", "admin", False),
            ("Community Highlight", "Top teams featured on the dashboard.", "general", "student", False),
        ]

        announcements = []
        for idx, (title, content, ann_type, target_role, pinned) in enumerate(announcement_specs):
            ann = Announcement(
                id=_uid(),
                title=title,
                content=content,
                type=ann_type,
                target_role=target_role,
                author_id=admin_user.id,
                pinned=pinned,
                expires_at=None if pinned else now + timedelta(days=20 + idx),
                created_at=now - timedelta(days=idx * 2),
            )
            db.session.add(ann)
            announcements.append(ann)

        for ann in announcements:
            readers = rnd.sample(participants, rnd.randint(5, 18))
            for reader in readers:
                db.session.add(AnnouncementRead(announcement_id=ann.id, participant_id=reader.id))

        ticket_subjects = ["Technical Issue", "Team Issue", "Event Question", "Other"]
        for _ in range(10):
            owner = rnd.choice(participants)
            status = rnd.choice(["open", "in_progress", "resolved"])
            db.session.add(
                SupportTicket(
                    id=_uid(),
                    user_id=owner.id,
                    subject=rnd.choice(ticket_subjects),
                    message="Need support regarding event workflow and team assignment.",
                    status=status,
                    response="We reviewed your request and applied the needed update." if status == "resolved" else None,
                    responded_at=now - timedelta(days=rnd.randint(1, 10)) if status == "resolved" else None,
                    created_at=now - timedelta(days=rnd.randint(2, 45)),
                )
            )

        db.session.commit()
        print("Seed complete: users, participants, skills, events, teams, judges, scores, announcements, tickets.")
