"""Seed script for Indonesia insurance CRM mock database."""
from datetime import date, datetime, time, timedelta

from app.data.database import Base, SessionLocal, engine
from app.data.models.entities import (
    BenefitCategory,
    Claim,
    ClaimQuery,
    ClaimStatus,
    ClaimTimeline,
    ClaimType,
    Complaint,
    ComplaintPriority,
    ComplaintStatus,
    CoveredTreatment,
    Document,
    DocumentStatus,
    Exclusion,
    Interaction,
    InteractionChannel,
    KycStatus,
    Member,
    MemberStatus,
    MemberType,
    NetworkHospital,
    PaymentStatus,
    Policy,
    PolicyMember,
    PolicyNetwork,
    PolicyStatus,
    PolicyType,
    PolicyUtilization,
    PreAuth,
    PreAuthStatus,
    PremiumFrequency,
    RelationshipType,
    WaitingPeriod,
)


def d(y, m, day):
    return date(y, m, day)


def seed():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        _seed_hospitals(db)
        _seed_personas(db)
        db.commit()
        print("Database seeded successfully with Indonesia demo insurance CRM data.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _seed_hospitals(db):
    hospitals = [
        NetworkHospital(
            hospital_id="HSP001",
            name="RS Pondok Indah",
            address="Jl. Metro Duta Kav. UE",
            city="Jakarta",
            state="DKI Jakarta",
            pincode="12310",
            network_tier="tier_1",
            cashless_enabled=True,
            specialties="cardiology,multi_specialty,maternity",
            contact_phone="0217657525",
            provider_code="ID-RSP001",
        ),
        NetworkHospital(
            hospital_id="HSP002",
            name="Siloam Hospitals Kebon Jeruk",
            address="Jl. Perjuangan No. 8",
            city="Jakarta",
            state="DKI Jakarta",
            pincode="11530",
            network_tier="tier_1",
            cashless_enabled=True,
            specialties="orthopedics,neurology,multi_specialty",
            contact_phone="02125651700",
            provider_code="ID-SLM002",
        ),
        NetworkHospital(
            hospital_id="HSP003",
            name="RSUD Dr. Soetomo",
            address="Jl. Mayjen Prof. Dr. Moestopo No. 6–8",
            city="Surabaya",
            state="Jawa Timur",
            pincode="60286",
            network_tier="tier_1",
            cashless_enabled=True,
            specialties="oncology,cardiology,emergency",
            contact_phone="0315501078",
            provider_code="ID-STM003",
        ),
        NetworkHospital(
            hospital_id="HSP004",
            name="RS Santosa Bandung Central",
            address="Jl. Kebon Jati No. 38",
            city="Bandung",
            state="Jawa Barat",
            pincode="40181",
            network_tier="tier_2",
            cashless_enabled=True,
            specialties="general surgery,maternity",
            contact_phone="0227311731",
            provider_code="ID-STB004",
        ),
        NetworkHospital(
            hospital_id="HSP005",
            name="RS Primaya Medan",
            address="Jl. Gatot Subroto No. 189",
            city="Medan",
            state="Sumatera Utara",
            pincode="20119",
            network_tier="tier_2",
            cashless_enabled=False,
            specialties="general medicine",
            contact_phone="0614147000",
            provider_code="ID-PRM005",
        ),
        NetworkHospital(
            hospital_id="HSP006",
            name="Siloam Hospital Bali",
            address="Jl. Sunset Road No. 818",
            city="Denpasar",
            state="Bali",
            pincode="80361",
            network_tier="tier_1",
            cashless_enabled=True,
            specialties="pediatrics,general surgery,radiology,emergency",
            contact_phone="0361779900",
            provider_code="ID-SLM006",
        ),
    ]
    db.add_all(hospitals)
    db.flush()
    return hospitals


def _add_standard_benefits(db, policy_id: int, sum_insured: float, room_utilized: float = 0):
    benefits = [
        ("room_rent", "Biaya Kamar", sum_insured * 0.01, room_utilized),
        ("icu", "Biaya ICU", sum_insured * 0.02, 0),
        ("ambulance", "Ambulans", 2_500_000, 0),
        ("maternity", "Persalinan", 25_000_000, 0),
        ("daycare", "Prosedur Rawat Jalan / Day Care", sum_insured * 0.05, 0),
        ("pre_post_hospitalization", "Pra/Pasca Rawat Inap", sum_insured * 0.1, 0),
        ("health_checkup", "Medical Check-up Tahunan", 2_500_000, 0),
    ]
    for cat, name, limit, utilized in benefits:
        db.add(
            BenefitCategory(
                policy_id=policy_id,
                category=cat,
                display_name=name,
                limit_amount=limit,
                limit_type="per_year",
                co_pay_percent=10 if cat == "room_rent" else 0,
                waiting_period_days=730 if cat == "maternity" else 30,
                waiting_period_met=cat != "maternity",
                covered="yes",
                utilized_amount=utilized,
                remaining_amount=max(limit - utilized, 0),
            )
        )


def _add_standard_treatments(db, policy_id: int):
    treatments = [
        ("surgery", "Apendektomi", "K35.80", "yes", 0, None),
        ("surgery", "Operasi Katarak", "H25.9", "with_sub_limit", 730, 20_000_000),
        ("maternity", "Persalinan Normal", "O80", "yes", 730, 25_000_000),
        ("daycare", "Dialisis", "N18.9", "yes", 30, None),
        ("medical", "Perawatan Demam Berdarah (DBD)", "A90", "yes", 30, None),
    ]
    for cat, proc, icd, covered, wait, max_amt in treatments:
        db.add(
            CoveredTreatment(
                policy_id=policy_id,
                category=cat,
                procedure_name=proc,
                icd10_code=icd,
                covered=covered,
                waiting_period_days=wait,
                max_amount=max_amt,
            )
        )


def _add_standard_exclusions(db, policy_id: int):
    exclusions = [
        ("EX001", "Perawatan kosmetik dan estetika", True),
        ("EX002", "Cedera yang disengaja sendiri", True),
        ("EX003", "Perang, nuklir, dan kontaminasi kimia", True),
    ]
    for code, desc, perm in exclusions:
        db.add(Exclusion(policy_id=policy_id, exclusion_code=code, description=desc, permanent=perm))


def _add_waiting_periods(db, policy_id: int, maternity_met: bool = False):
    periods = [
        ("initial", 30, True, "Masa tunggu awal untuk semua klaim"),
        ("pre_existing_disease", 730, True, "Masa tunggu penyakit bawaan / pre-existing"),
        ("maternity", 730, maternity_met, "Masa tunggu manfaat persalinan"),
        ("specific_diseases", 730, True, "Katarak, hernia, penggantian sendi"),
    ]
    for ptype, days, met, desc in periods:
        db.add(
            WaitingPeriod(
                policy_id=policy_id,
                period_type=ptype,
                waiting_days=days,
                met=met,
                description=desc,
            )
        )


def _link_policy_hospitals(db, policy_id: int):
    hospitals = db.query(NetworkHospital).all()
    for h in hospitals:
        db.add(
            PolicyNetwork(
                policy_id=policy_id,
                hospital_id=h.id,
                cashless_available=h.cashless_enabled,
                co_pay_override_percent=10 if h.network_tier == "tier_2" else None,
            )
        )


def _seed_personas(db):
    today = date.today()

    # Persona 1: Active individual, no claims — Jakarta
    m1 = Member(
        member_id="MEM001",
        full_name="Budi Santoso",
        dob=d(1988, 3, 15),
        gender="male",
        mobile="081234567890",
        email="budi.santoso@email.com",
        address_line="Jl. Kemang Raya No. 12",
        city="Jakarta",
        state="DKI Jakarta",
        pincode="12730",
        kyc_status=KycStatus.VERIFIED,
        health_card_number="HC-2024-001234",
        tpa_member_id="TPA-M-081234",
        bank_account_number="XXXX1234",
        bank_ifsc="CENAIDJA",
        bank_name="Bank BCA",
        nominee_name="Sari Santoso",
        nominee_relation="spouse",
        status=MemberStatus.ACTIVE,
    )
    db.add(m1)
    db.flush()

    p1 = Policy(
        policy_number="POL-HS-2024-001",
        product_name="Proteksi Sehat Plus",
        product_code="HSP-ID",
        policy_type=PolicyType.INDIVIDUAL,
        status=PolicyStatus.ACTIVE,
        start_date=d(2024, 4, 1),
        end_date=d(2025, 3, 31),
        renewal_date=d(2025, 4, 1),
        original_inception_date=d(2024, 4, 1),
        times_renewed=0,
        premium_amount=8_500_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        last_premium_paid_date=d(2024, 3, 28),
        sum_insured=250_000_000,
        geographic_coverage="indonesia",
        co_pay_percent=10,
        no_claim_bonus_percent=20,
        ncb_amount=50_000_000,
        restoration_benefit=True,
        tpa_name="AdMedika",
        tpa_id="TPA001",
        tpa_helpline="1500-123",
        insurer_name="Global Excel Indonesia",
        branch_code="JKT-001",
        agent_name="Rina Kusuma",
        agent_contact="081290001111",
        policy_document_url="https://docs.example.com/policies/POL-HS-2024-001.pdf",
    )
    db.add(p1)
    db.flush()
    db.add(PolicyMember(policy_id=p1.id, member_id="MEM001", role="primary", covered_from=p1.start_date, covered_to=p1.end_date))
    db.add(
        PolicyUtilization(
            policy_id=p1.id,
            policy_year="2024-25",
            sum_insured_total=250_000_000,
            sum_insured_utilized=0,
            sum_insured_remaining=250_000_000,
            restoration_remaining=250_000_000,
        )
    )
    _add_standard_benefits(db, p1.id, 250_000_000)
    _add_standard_treatments(db, p1.id)
    _add_standard_exclusions(db, p1.id)
    _add_waiting_periods(db, p1.id)
    _link_policy_hospitals(db, p1.id)

    db.add(
        Interaction(
            member_id="MEM001",
            channel=InteractionChannel.BOT,
            bot_name="policy_bot",
            intent="coverage_check",
            summary="Member asked about room rent limit and network hospitals in Jakarta",
            sentiment="neutral",
            related_policy_number="POL-HS-2024-001",
        )
    )

    # Persona 2: Family floater with settled claim — Bandung
    m2 = Member(
        member_id="MEM002",
        full_name="Siti Aminah",
        dob=d(1985, 7, 22),
        gender="female",
        mobile="081234567891",
        email="siti.aminah@email.com",
        address_line="Jl. Dago No. 45",
        city="Bandung",
        state="Jawa Barat",
        pincode="40135",
        kyc_status=KycStatus.VERIFIED,
        health_card_number="HC-2023-005678",
        tpa_member_id="TPA-M-081235",
        nominee_name="Rudi Hartono",
        nominee_relation="spouse",
        status=MemberStatus.ACTIVE,
    )
    m2_spouse = Member(
        member_id="MEM002A",
        full_name="Rudi Hartono",
        dob=d(1983, 11, 5),
        gender="male",
        mobile="081234567891",
        email="siti.aminah@email.com",
        address_line="Jl. Dago No. 45",
        city="Bandung",
        state="Jawa Barat",
        pincode="40135",
        kyc_status=KycStatus.VERIFIED,
        member_type=MemberType.DEPENDENT,
        relationship_to_primary=RelationshipType.SPOUSE,
        primary_member_id="MEM002",
        status=MemberStatus.ACTIVE,
    )
    m2_child = Member(
        member_id="MEM002B",
        full_name="Andi Hartono",
        dob=d(2015, 2, 10),
        gender="male",
        mobile="081234567891",
        email="siti.aminah@email.com",
        address_line="Jl. Dago No. 45",
        city="Bandung",
        state="Jawa Barat",
        pincode="40135",
        kyc_status=KycStatus.VERIFIED,
        member_type=MemberType.DEPENDENT,
        relationship_to_primary=RelationshipType.CHILD,
        primary_member_id="MEM002",
        status=MemberStatus.ACTIVE,
    )
    db.add_all([m2, m2_spouse, m2_child])
    db.flush()

    p2 = Policy(
        policy_number="POL-HS-2023-045",
        product_name="Keluarga Sehat Gold",
        product_code="HSP-FF",
        policy_type=PolicyType.FAMILY_FLOATER,
        status=PolicyStatus.ACTIVE,
        start_date=d(2024, 4, 1),
        end_date=d(2025, 3, 31),
        renewal_date=d(2025, 4, 1),
        original_inception_date=d(2022, 4, 1),
        times_renewed=2,
        premium_amount=15_000_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        last_premium_paid_date=d(2024, 3, 25),
        sum_insured=500_000_000,
        sum_insured_type="floater",
        geographic_coverage="indonesia",
        co_pay_percent=10,
        no_claim_bonus_percent=10,
        ncb_amount=50_000_000,
        restoration_benefit=True,
        tpa_name="AdMedika",
        tpa_id="TPA001",
        tpa_helpline="1500-123",
        insurer_name="Global Excel Indonesia",
        branch_code="BDG-001",
        policy_document_url="https://docs.example.com/policies/POL-HS-2023-045.pdf",
    )
    db.add(p2)
    db.flush()
    for mid in ["MEM002", "MEM002A", "MEM002B"]:
        db.add(
            PolicyMember(
                policy_id=p2.id,
                member_id=mid,
                role="primary" if mid == "MEM002" else "dependent",
                covered_from=p2.start_date,
                covered_to=p2.end_date,
            )
        )
    db.add(
        PolicyUtilization(
            policy_id=p2.id,
            policy_year="2024-25",
            sum_insured_total=500_000_000,
            sum_insured_utilized=92_500_000,
            sum_insured_remaining=407_500_000,
            restoration_used=False,
            restoration_remaining=500_000_000,
            claim_count_ytd=1,
        )
    )
    _add_standard_benefits(db, p2.id, 500_000_000, room_utilized=4_250_000)
    _add_standard_treatments(db, p2.id)
    _add_standard_exclusions(db, p2.id)
    _add_waiting_periods(db, p2.id)
    _link_policy_hospitals(db, p2.id)

    c2 = Claim(
        claim_number="CLM-2024-78901",
        policy_id=p2.id,
        member_id="MEM002B",
        claim_type=ClaimType.CASHLESS,
        status=ClaimStatus.SETTLED,
        hospital_id="HSP004",
        hospital_name="RS Santosa Bandung Central",
        admission_date=d(2024, 8, 5),
        discharge_date=d(2024, 8, 8),
        diagnosis="Apendisitis Akut",
        procedure_name="Apendektomi Laparoskopik",
        icd10_code="K35.80",
        claimed_amount=97_500_000,
        approved_amount=92_500_000,
        deduction_amount=5_000_000,
        deduction_reasons="Batas biaya kamar 1% SI terlampaui (Rp 5.000.000/hari) selama 1 hari",
        settlement_amount=92_500_000,
        settlement_date=d(2024, 8, 20),
        settlement_mode="cashless",
        current_stage="Claim settled",
        tpa_reference_number="TPA-REF-78901",
        assigned_adjuster="Bayu Prakoso",
    )
    db.add(c2)
    db.flush()
    db.add(ClaimTimeline(claim_id=c2.id, status="submitted", stage="Klaim diajukan di rumah sakit", occurred_at=datetime(2024, 8, 5, 10, 0)))
    db.add(ClaimTimeline(claim_id=c2.id, status="approved", stage="Pra-otorisasi disetujui, perawatan selesai", occurred_at=datetime(2024, 8, 8, 14, 0)))
    db.add(ClaimTimeline(claim_id=c2.id, status="settled", stage="Tagihan akhir disetujui dan diselesaikan", occurred_at=datetime(2024, 8, 20, 11, 0)))

    # Persona 3: Cashless claim in progress — Surabaya
    m3 = Member(
        member_id="MEM003",
        full_name="Agus Wijaya",
        dob=d(1975, 12, 1),
        gender="male",
        mobile="081234567892",
        email="agus.wijaya@email.com",
        address_line="Jl. Darmo No. 88",
        city="Surabaya",
        state="Jawa Timur",
        pincode="60241",
        kyc_status=KycStatus.VERIFIED,
        health_card_number="HC-2022-009012",
        tpa_member_id="TPA-M-081236",
        status=MemberStatus.ACTIVE,
    )
    db.add(m3)
    db.flush()

    p3 = Policy(
        policy_number="POL-HS-2022-112",
        product_name="Proteksi Sehat Premium",
        product_code="HSP-PRM",
        policy_type=PolicyType.INDIVIDUAL,
        status=PolicyStatus.ACTIVE,
        start_date=d(2024, 4, 1),
        end_date=d(2025, 3, 31),
        renewal_date=d(2025, 4, 1),
        original_inception_date=d(2021, 4, 1),
        times_renewed=3,
        premium_amount=22_000_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        last_premium_paid_date=d(2024, 3, 20),
        sum_insured=750_000_000,
        geographic_coverage="indonesia",
        co_pay_percent=10,
        no_claim_bonus_percent=25,
        ncb_amount=187_500_000,
        restoration_benefit=True,
        tpa_name="Garda Medika",
        tpa_id="TPA002",
        tpa_helpline="1500-456",
        insurer_name="Global Excel Indonesia",
        branch_code="SBY-003",
        policy_document_url="https://docs.example.com/policies/POL-HS-2022-112.pdf",
    )
    db.add(p3)
    db.flush()
    db.add(PolicyMember(policy_id=p3.id, member_id="MEM003", role="primary", covered_from=p3.start_date, covered_to=p3.end_date))
    db.add(
        PolicyUtilization(
            policy_id=p3.id,
            policy_year="2024-25",
            sum_insured_total=750_000_000,
            sum_insured_utilized=0,
            sum_insured_remaining=750_000_000,
            restoration_remaining=750_000_000,
        )
    )
    _add_standard_benefits(db, p3.id, 750_000_000)
    _add_standard_treatments(db, p3.id)
    _add_standard_exclusions(db, p3.id)
    _add_waiting_periods(db, p3.id)
    _link_policy_hospitals(db, p3.id)

    pa3 = PreAuth(
        preauth_number="PA-2025-00123",
        policy_id=p3.id,
        member_id="MEM003",
        hospital_id="HSP003",
        hospital_name="RSUD Dr. Soetomo",
        requested_procedure="Angioplasti Koroner",
        requested_amount=175_000_000,
        status=PreAuthStatus.APPROVED,
        approved_amount=160_000_000,
        validity_from=today - timedelta(days=2),
        validity_to=today + timedelta(days=5),
    )
    db.add(pa3)
    db.flush()

    c3 = Claim(
        claim_number="CLM-2025-45678",
        policy_id=p3.id,
        member_id="MEM003",
        claim_type=ClaimType.CASHLESS,
        status=ClaimStatus.UNDER_REVIEW,
        hospital_id="HSP003",
        hospital_name="RSUD Dr. Soetomo",
        admission_date=today - timedelta(days=1),
        diagnosis="Penyakit Jantung Koroner",
        procedure_name="Angioplasti Koroner dengan Stent",
        icd10_code="I25.10",
        claimed_amount=175_000_000,
        approved_amount=0,
        current_stage="Medical review in progress",
        tpa_reference_number="TPA-REF-45678",
        assigned_adjuster="Nina Safitri",
        sla_due_date=today + timedelta(days=3),
    )
    db.add(c3)
    db.flush()
    pa3.linked_claim_id = c3.id
    now = datetime.utcnow()
    db.add(ClaimTimeline(claim_id=c3.id, status="submitted", stage="Klaim cashless dimulai dengan pra-otorisasi PA-2025-00123", occurred_at=now))
    db.add(ClaimTimeline(claim_id=c3.id, status="under_review", stage="Tim medis meninjau protokol pengobatan", occurred_at=now))

    # Persona 4: Query raised + pending docs — Jakarta
    m4 = Member(
        member_id="MEM004",
        full_name="Dewi Lestari",
        dob=d(1990, 5, 18),
        gender="female",
        mobile="081234567893",
        email="dewi.lestari@email.com",
        address_line="Jl. Sudirman Kav. 52",
        city="Jakarta",
        state="DKI Jakarta",
        pincode="12190",
        kyc_status=KycStatus.VERIFIED,
        health_card_number="HC-2023-003456",
        tpa_member_id="TPA-M-081237",
        bank_account_number="XXXX5678",
        bank_ifsc="BMRIIDJA",
        bank_name="Bank Mandiri",
        status=MemberStatus.ACTIVE,
    )
    db.add(m4)
    db.flush()

    p4 = Policy(
        policy_number="POL-HS-2023-078",
        product_name="Proteksi Sehat Plus",
        product_code="HSP-ID",
        policy_type=PolicyType.INDIVIDUAL,
        status=PolicyStatus.ACTIVE,
        start_date=d(2024, 4, 1),
        end_date=d(2025, 3, 31),
        renewal_date=d(2025, 4, 1),
        original_inception_date=d(2023, 4, 1),
        times_renewed=1,
        premium_amount=10_500_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        last_premium_paid_date=d(2024, 3, 15),
        sum_insured=375_000_000,
        geographic_coverage="indonesia",
        co_pay_percent=10,
        tpa_name="AdMedika",
        tpa_id="TPA001",
        tpa_helpline="1500-123",
        insurer_name="Global Excel Indonesia",
        branch_code="JKT-002",
        policy_document_url="https://docs.example.com/policies/POL-HS-2023-078.pdf",
    )
    db.add(p4)
    db.flush()
    db.add(PolicyMember(policy_id=p4.id, member_id="MEM004", role="primary", covered_from=p4.start_date, covered_to=p4.end_date))
    db.add(
        PolicyUtilization(
            policy_id=p4.id,
            policy_year="2024-25",
            sum_insured_total=375_000_000,
            sum_insured_utilized=0,
            sum_insured_remaining=375_000_000,
            restoration_remaining=375_000_000,
        )
    )
    _add_standard_benefits(db, p4.id, 375_000_000)
    _add_standard_treatments(db, p4.id)
    _add_standard_exclusions(db, p4.id)
    _add_waiting_periods(db, p4.id)
    _link_policy_hospitals(db, p4.id)

    c4 = Claim(
        claim_number="CLM-2025-33456",
        policy_id=p4.id,
        member_id="MEM004",
        claim_type=ClaimType.REIMBURSEMENT,
        status=ClaimStatus.QUERY_RAISED,
        hospital_name="RS Cipto Mangunkusumo",
        admission_date=d(2025, 1, 10),
        discharge_date=d(2025, 1, 15),
        diagnosis="Demam Berdarah Dengue dengan komplikasi",
        procedure_name="Perawatan konservatif",
        icd10_code="A90",
        claimed_amount=42_500_000,
        approved_amount=0,
        current_stage="Query raised - awaiting discharge summary",
        tpa_reference_number="TPA-REF-33456",
        assigned_adjuster="Fajar Nugraha",
        sla_due_date=today + timedelta(days=7),
    )
    db.add(c4)
    db.flush()
    db.add(
        ClaimQuery(
            claim_id=c4.id,
            query_text="Mohon kirim resume medis lengkap beserta rincian tagihan itemized",
            raised_date=today - timedelta(days=3),
            response_due_date=today + timedelta(days=4),
            status="open",
        )
    )
    db.add(ClaimTimeline(claim_id=c4.id, status="submitted", stage="Klaim reimbursement diajukan", occurred_at=datetime(2025, 1, 20, 9, 0)))
    db.add(ClaimTimeline(claim_id=c4.id, status="query_raised", stage="Query diajukan untuk resume medis", occurred_at=datetime.utcnow()))
    db.add(
        Document(
            related_entity_type="claim",
            related_entity_id="CLM-2025-33456",
            claim_id=c4.id,
            document_type="discharge_summary",
            status=DocumentStatus.PENDING,
            requested_date=today - timedelta(days=3),
            due_date=today + timedelta(days=4),
            requested_by="adjuster",
            member_id="MEM004",
        )
    )
    db.add(
        Document(
            related_entity_type="claim",
            related_entity_id="CLM-2025-33456",
            claim_id=c4.id,
            document_type="investigation_report",
            status=DocumentStatus.PENDING,
            requested_date=today - timedelta(days=3),
            due_date=today + timedelta(days=4),
            requested_by="adjuster",
            member_id="MEM004",
        )
    )

    # Persona 5: Reimbursement settled with deductions — Medan
    m5 = Member(
        member_id="MEM005",
        full_name="Eko Prasetyo",
        dob=d(1978, 9, 30),
        gender="male",
        mobile="081234567894",
        email="eko.prasetyo@email.com",
        address_line="Jl. Gatot Subroto No. 50",
        city="Medan",
        state="Sumatera Utara",
        pincode="20112",
        kyc_status=KycStatus.VERIFIED,
        health_card_number="HC-2021-007890",
        tpa_member_id="TPA-M-081238",
        bank_account_number="XXXX9012",
        bank_ifsc="BRINIDJA",
        bank_name="Bank BRI",
        status=MemberStatus.ACTIVE,
    )
    db.add(m5)
    db.flush()

    p5 = Policy(
        policy_number="POL-HS-2021-234",
        product_name="Proteksi Sehat Classic",
        product_code="HSP-CLS",
        policy_type=PolicyType.INDIVIDUAL,
        status=PolicyStatus.ACTIVE,
        start_date=d(2024, 4, 1),
        end_date=d(2025, 3, 31),
        renewal_date=d(2025, 4, 1),
        original_inception_date=d(2020, 4, 1),
        times_renewed=4,
        premium_amount=12_000_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        last_premium_paid_date=d(2024, 3, 10),
        sum_insured=500_000_000,
        geographic_coverage="indonesia",
        co_pay_percent=10,
        co_pay_non_network_percent=20,
        no_claim_bonus_percent=15,
        ncb_amount=75_000_000,
        restoration_benefit=True,
        tpa_name="AdMedika",
        tpa_id="TPA001",
        tpa_helpline="1500-123",
        insurer_name="Global Excel Indonesia",
        branch_code="MDN-004",
        policy_document_url="https://docs.example.com/policies/POL-HS-2021-234.pdf",
    )
    db.add(p5)
    db.flush()
    db.add(PolicyMember(policy_id=p5.id, member_id="MEM005", role="primary", covered_from=p5.start_date, covered_to=p5.end_date))
    db.add(
        PolicyUtilization(
            policy_id=p5.id,
            policy_year="2024-25",
            sum_insured_total=500_000_000,
            sum_insured_utilized=36_000_000,
            sum_insured_remaining=464_000_000,
            restoration_remaining=500_000_000,
            claim_count_ytd=1,
        )
    )
    _add_standard_benefits(db, p5.id, 500_000_000, room_utilized=2_500_000)
    _add_standard_treatments(db, p5.id)
    _add_standard_exclusions(db, p5.id)
    _add_waiting_periods(db, p5.id)
    _link_policy_hospitals(db, p5.id)

    c5 = Claim(
        claim_number="CLM-2024-56789",
        policy_id=p5.id,
        member_id="MEM005",
        claim_type=ClaimType.REIMBURSEMENT,
        status=ClaimStatus.SETTLED,
        hospital_id="HSP005",
        hospital_name="RS Primaya Medan",
        admission_date=d(2024, 11, 1),
        discharge_date=d(2024, 11, 4),
        diagnosis="Pneumonia Viral",
        procedure_name="Rawat inap dan antibiotik IV",
        icd10_code="J18.9",
        claimed_amount=47_500_000,
        approved_amount=36_000_000,
        deduction_amount=11_500_000,
        deduction_reasons="Co-pay RS non-jaringan 20% (Rp 7.500.000); kelebihan biaya kamar Rp 2.500.000; item non-medis Rp 1.500.000",
        settlement_amount=36_000_000,
        settlement_date=d(2024, 12, 5),
        settlement_mode="transfer",
        settlement_utr="TRF20241205001234",
        current_stage="Settled via bank transfer",
        tpa_reference_number="TPA-REF-56789",
        assigned_adjuster="Putri Melati",
    )
    db.add(c5)
    db.flush()
    db.add(ClaimTimeline(claim_id=c5.id, status="submitted", stage="Klaim reimbursement diajukan", occurred_at=datetime(2024, 11, 10, 10, 0)))
    db.add(ClaimTimeline(claim_id=c5.id, status="approved", stage="Klaim disetujui dengan potongan", occurred_at=datetime(2024, 11, 25, 14, 0)))
    db.add(ClaimTimeline(claim_id=c5.id, status="settled", stage="Pembayaran Rp 36.000.000 dikreditkan via transfer", occurred_at=datetime(2024, 12, 5, 9, 0)))

    # Persona 6: Claim rejected (waiting period) — Denpasar
    m6 = Member(
        member_id="MEM006",
        full_name="Fitri Handayani",
        dob=d(1992, 1, 25),
        gender="female",
        mobile="081234567895",
        email="fitri.handayani@email.com",
        address_line="Jl. Teuku Umar No. 21",
        city="Denpasar",
        state="Bali",
        pincode="80114",
        kyc_status=KycStatus.VERIFIED,
        health_card_number="HC-2025-001111",
        tpa_member_id="TPA-M-081239",
        status=MemberStatus.ACTIVE,
    )
    db.add(m6)
    db.flush()

    p6 = Policy(
        policy_number="POL-HS-2025-012",
        product_name="Proteksi Sehat Plus",
        product_code="HSP-ID",
        policy_type=PolicyType.INDIVIDUAL,
        status=PolicyStatus.ACTIVE,
        start_date=d(2025, 1, 1),
        end_date=d(2025, 12, 31),
        renewal_date=d(2026, 1, 1),
        original_inception_date=d(2025, 1, 1),
        times_renewed=0,
        premium_amount=9_000_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        last_premium_paid_date=d(2024, 12, 28),
        sum_insured=250_000_000,
        geographic_coverage="indonesia",
        co_pay_percent=10,
        tpa_name="AdMedika",
        tpa_id="TPA001",
        tpa_helpline="1500-123",
        insurer_name="Global Excel Indonesia",
        branch_code="DPS-005",
        policy_document_url="https://docs.example.com/policies/POL-HS-2025-012.pdf",
    )
    db.add(p6)
    db.flush()
    db.add(
        PolicyMember(
            policy_id=p6.id,
            member_id="MEM006",
            role="primary",
            covered_from=p6.start_date,
            covered_to=p6.end_date,
            pre_existing_disease_declared=True,
        )
    )
    db.add(
        PolicyUtilization(
            policy_id=p6.id,
            policy_year="2025",
            sum_insured_total=250_000_000,
            sum_insured_utilized=0,
            sum_insured_remaining=250_000_000,
            restoration_remaining=250_000_000,
        )
    )
    _add_standard_benefits(db, p6.id, 250_000_000)
    _add_standard_treatments(db, p6.id)
    _add_standard_exclusions(db, p6.id)
    _add_waiting_periods(db, p6.id, maternity_met=False)
    _link_policy_hospitals(db, p6.id)

    c6 = Claim(
        claim_number="CLM-2025-99001",
        policy_id=p6.id,
        member_id="MEM006",
        claim_type=ClaimType.REIMBURSEMENT,
        status=ClaimStatus.REJECTED,
        hospital_name="RS BaliMed Denpasar",
        admission_date=d(2025, 2, 1),
        discharge_date=d(2025, 2, 5),
        diagnosis="Persalinan - Normal Delivery",
        procedure_name="Persalinan Normal",
        icd10_code="O80",
        claimed_amount=32_500_000,
        approved_amount=0,
        deduction_amount=32_500_000,
        deduction_reasons="Masa tunggu persalinan 730 hari belum terpenuhi. Mulai polis: 01-Jan-2025",
        settlement_amount=0,
        current_stage="Rejected - waiting period not met",
        tpa_reference_number="TPA-REF-99001",
        assigned_adjuster="Wulan Sari",
    )
    db.add(c6)
    db.flush()
    db.add(ClaimTimeline(claim_id=c6.id, status="submitted", stage="Klaim reimbursement persalinan diajukan", occurred_at=datetime(2025, 2, 10, 11, 0)))
    db.add(ClaimTimeline(claim_id=c6.id, status="rejected", stage="Ditolak karena masa tunggu persalinan", occurred_at=datetime(2025, 2, 15, 15, 0)))

    # Persona 7: Grace period — Semarang
    m7 = Member(
        member_id="MEM007",
        full_name="Hendra Gunawan",
        dob=d(1980, 6, 12),
        gender="male",
        mobile="081234567896",
        email="hendra.gunawan@email.com",
        address_line="Jl. Pandanaran No. 12",
        city="Semarang",
        state="Jawa Tengah",
        pincode="50241",
        kyc_status=KycStatus.VERIFIED,
        health_card_number="HC-2020-004567",
        tpa_member_id="TPA-M-081240",
        status=MemberStatus.ACTIVE,
    )
    db.add(m7)
    db.flush()

    p7 = Policy(
        policy_number="POL-HS-2020-567",
        product_name="Proteksi Sehat Classic",
        product_code="HSP-CLS",
        policy_type=PolicyType.INDIVIDUAL,
        status=PolicyStatus.GRACE_PERIOD,
        start_date=d(2024, 4, 1),
        end_date=d(2025, 3, 31),
        renewal_date=d(2025, 4, 1),
        grace_period_end_date=d(2025, 4, 30),
        original_inception_date=d(2019, 4, 1),
        times_renewed=5,
        premium_amount=11_000_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.OVERDUE,
        last_premium_paid_date=d(2024, 3, 30),
        sum_insured=400_000_000,
        geographic_coverage="indonesia",
        co_pay_percent=10,
        tpa_name="AdMedika",
        tpa_id="TPA001",
        tpa_helpline="1500-123",
        insurer_name="Global Excel Indonesia",
        branch_code="SMG-006",
        policy_document_url="https://docs.example.com/policies/POL-HS-2020-567.pdf",
    )
    db.add(p7)
    db.flush()
    db.add(PolicyMember(policy_id=p7.id, member_id="MEM007", role="primary", covered_from=p7.start_date, covered_to=p7.end_date))
    db.add(
        PolicyUtilization(
            policy_id=p7.id,
            policy_year="2024-25",
            sum_insured_total=400_000_000,
            sum_insured_utilized=0,
            sum_insured_remaining=400_000_000,
            restoration_remaining=400_000_000,
        )
    )
    _add_standard_benefits(db, p7.id, 400_000_000)
    _add_standard_treatments(db, p7.id)
    _add_standard_exclusions(db, p7.id)
    _add_waiting_periods(db, p7.id)
    _link_policy_hospitals(db, p7.id)

    # Persona 8: Escalated complaint — Yogyakarta
    m8 = Member(
        member_id="MEM008",
        full_name="Indah Permata",
        dob=d(1987, 4, 8),
        gender="female",
        mobile="081234567897",
        email="indah.permata@email.com",
        address_line="Jl. Malioboro No. 33",
        city="Yogyakarta",
        state="DI Yogyakarta",
        pincode="55213",
        kyc_status=KycStatus.VERIFIED,
        health_card_number="HC-2022-008901",
        tpa_member_id="TPA-M-081241",
        status=MemberStatus.ACTIVE,
    )
    db.add(m8)
    db.flush()

    p8 = Policy(
        policy_number="POL-HS-2022-345",
        product_name="Proteksi Sehat Plus",
        product_code="HSP-ID",
        policy_type=PolicyType.INDIVIDUAL,
        status=PolicyStatus.ACTIVE,
        start_date=d(2024, 4, 1),
        end_date=d(2025, 3, 31),
        renewal_date=d(2025, 4, 1),
        original_inception_date=d(2022, 4, 1),
        times_renewed=2,
        premium_amount=10_000_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        last_premium_paid_date=d(2024, 3, 22),
        sum_insured=375_000_000,
        geographic_coverage="indonesia",
        co_pay_percent=10,
        tpa_name="AdMedika",
        tpa_id="TPA001",
        tpa_helpline="1500-123",
        insurer_name="Global Excel Indonesia",
        branch_code="YGY-007",
        policy_document_url="https://docs.example.com/policies/POL-HS-2022-345.pdf",
    )
    db.add(p8)
    db.flush()
    db.add(PolicyMember(policy_id=p8.id, member_id="MEM008", role="primary", covered_from=p8.start_date, covered_to=p8.end_date))
    db.add(
        PolicyUtilization(
            policy_id=p8.id,
            policy_year="2024-25",
            sum_insured_total=375_000_000,
            sum_insured_utilized=0,
            sum_insured_remaining=375_000_000,
            restoration_remaining=375_000_000,
        )
    )
    _add_standard_benefits(db, p8.id, 375_000_000)
    _add_standard_treatments(db, p8.id)
    _add_standard_exclusions(db, p8.id)
    _add_waiting_periods(db, p8.id)
    _link_policy_hospitals(db, p8.id)

    c8 = Claim(
        claim_number="CLM-2024-22334",
        policy_id=p8.id,
        member_id="MEM008",
        claim_type=ClaimType.CASHLESS,
        status=ClaimStatus.SETTLED,
        hospital_id="HSP001",
        hospital_name="RS Pondok Indah",
        admission_date=d(2024, 10, 1),
        discharge_date=d(2024, 10, 4),
        diagnosis="Batu Empedu",
        procedure_name="Kolesistektomi Laparoskopik",
        icd10_code="K80.20",
        claimed_amount=60_000_000,
        approved_amount=47_500_000,
        deduction_amount=12_500_000,
        deduction_reasons="Konsumsi non-medis dan kelebihan biaya kamar",
        settlement_amount=47_500_000,
        settlement_date=d(2024, 10, 25),
        settlement_mode="cashless",
        current_stage="Settled",
        tpa_reference_number="TPA-REF-22334",
    )
    db.add(c8)
    db.flush()

    db.add(
        Complaint(
            ticket_number="TKT-2024-8899",
            member_id="MEM008",
            policy_id=p8.id,
            claim_id=c8.id,
            category="wrong_deduction",
            priority=ComplaintPriority.HIGH,
            status=ComplaintStatus.ESCALATED,
            escalation_level="L2",
            description="Member keberatan potongan Rp 12.500.000 pada klaim operasi batu empedu. Mengklaim kamar kategori standar.",
            sla_target_date=today + timedelta(days=2),
            assigned_team="Grievance Redressal L2",
        )
    )
    db.add(
        Interaction(
            member_id="MEM008",
            channel=InteractionChannel.BOT,
            bot_name="complaint_bot",
            intent="escalation_status",
            summary="Member asked why complaint TKT-2024-8899 was escalated to L2",
            sentiment="negative",
            related_complaint_number="TKT-2024-8899",
            related_claim_number="CLM-2024-22334",
            handoff_to="human_agent",
        )
    )

    # Persona 9: Group / corporate — Jakarta
    m9 = Member(
        member_id="MEM009",
        full_name="Joko Nugroho",
        dob=d(1982, 8, 20),
        gender="male",
        mobile="081234567898",
        email="joko.nugroho@nusantara.tech",
        address_line="Jl. TB Simatupang Kav. 10",
        city="Jakarta",
        state="DKI Jakarta",
        pincode="12560",
        kyc_status=KycStatus.VERIFIED,
        employee_id="NT-EMP-4521",
        health_card_number="HC-GRP-2024-4521",
        tpa_member_id="TPA-M-081242",
        status=MemberStatus.ACTIVE,
    )
    m9_spouse = Member(
        member_id="MEM009A",
        full_name="Maya Nugroho",
        dob=d(1984, 3, 14),
        gender="female",
        mobile="081234567898",
        email="joko.nugroho@nusantara.tech",
        address_line="Jl. TB Simatupang Kav. 10",
        city="Jakarta",
        state="DKI Jakarta",
        pincode="12560",
        kyc_status=KycStatus.VERIFIED,
        member_type=MemberType.DEPENDENT,
        relationship_to_primary=RelationshipType.SPOUSE,
        primary_member_id="MEM009",
        status=MemberStatus.ACTIVE,
    )
    db.add_all([m9, m9_spouse])
    db.flush()

    p9 = Policy(
        policy_number="POL-GRP-2024-NT001",
        product_name="Asuransi Kesehatan Korporat",
        product_code="HSP-GRP",
        policy_type=PolicyType.GROUP,
        status=PolicyStatus.ACTIVE,
        start_date=d(2024, 4, 1),
        end_date=d(2025, 3, 31),
        renewal_date=d(2025, 4, 1),
        original_inception_date=d(2024, 4, 1),
        times_renewed=0,
        premium_amount=0,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        sum_insured=250_000_000,
        sum_insured_type="floater",
        geographic_coverage="indonesia",
        co_pay_percent=0,
        employer_name="Nusantara Tech Indonesia PT",
        tpa_name="AdMedika",
        tpa_id="TPA001",
        tpa_helpline="1500-123",
        insurer_name="Global Excel Indonesia",
        branch_code="JKT-GRP",
        policy_document_url="https://docs.example.com/policies/POL-GRP-2024-NT001.pdf",
    )
    db.add(p9)
    db.flush()
    for mid in ["MEM009", "MEM009A"]:
        db.add(
            PolicyMember(
                policy_id=p9.id,
                member_id=mid,
                role="primary" if mid == "MEM009" else "dependent",
                covered_from=p9.start_date,
                covered_to=p9.end_date,
            )
        )
    db.add(
        PolicyUtilization(
            policy_id=p9.id,
            policy_year="2024-25",
            sum_insured_total=250_000_000,
            sum_insured_utilized=0,
            sum_insured_remaining=250_000_000,
            restoration_remaining=250_000_000,
        )
    )
    _add_standard_benefits(db, p9.id, 250_000_000)
    _add_standard_treatments(db, p9.id)
    _add_standard_exclusions(db, p9.id)
    _add_waiting_periods(db, p9.id)
    _link_policy_hospitals(db, p9.id)

    # Global Excel Cognify scenarios 1-4: Chesly Agatha
    chesly = Member(
        member_id="MEM010",
        full_name="Chesly Agatha",
        dob=d(2020, 8, 15),
        gender="female",
        mobile="081299900010",
        email="chesly.agatha.demo@example.com",
        address_line="Jl. Sunset Road No. 10",
        city="Denpasar",
        state="Bali",
        pincode="80361",
        kyc_status=KycStatus.VERIFIED,
        member_type=MemberType.DEPENDENT,
        relationship_to_primary=RelationshipType.CHILD,
        health_card_number="8003456009",
        tpa_member_id="GE-8003456009",
        status=MemberStatus.ACTIVE,
    )
    db.add(chesly)
    db.flush()

    chesly_policy = Policy(
        policy_number="POL-GE-CHESLY-001",
        product_name="Global Excel Family Health Demo",
        product_code="GE-FAM",
        policy_type=PolicyType.FAMILY_FLOATER,
        status=PolicyStatus.ACTIVE,
        start_date=today - timedelta(days=120),
        end_date=today + timedelta(days=245),
        renewal_date=today + timedelta(days=246),
        original_inception_date=today - timedelta(days=850),
        times_renewed=2,
        premium_amount=18_000_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        last_premium_paid_date=today - timedelta(days=125),
        sum_insured=500_000_000,
        geographic_coverage="indonesia",
        co_pay_percent=0,
        tpa_name="Global Excel Indonesia",
        tpa_id="GEI001",
        tpa_helpline="1500-789",
        insurer_name="Global Excel Indonesia",
        branch_code="DPS-DEMO",
    )
    db.add(chesly_policy)
    db.flush()
    db.add(
        PolicyMember(
            policy_id=chesly_policy.id,
            member_id=chesly.member_id,
            role="dependent",
            covered_from=chesly_policy.start_date,
            covered_to=chesly_policy.end_date,
        )
    )
    db.add(
        PolicyUtilization(
            policy_id=chesly_policy.id,
            policy_year=str(today.year),
            sum_insured_total=500_000_000,
            sum_insured_utilized=0,
            sum_insured_remaining=500_000_000,
            restoration_remaining=500_000_000,
        )
    )
    _add_standard_benefits(db, chesly_policy.id, 500_000_000)
    _add_standard_treatments(db, chesly_policy.id)
    _add_standard_exclusions(db, chesly_policy.id)
    _add_waiting_periods(db, chesly_policy.id)
    _link_policy_hospitals(db, chesly_policy.id)

    db.add_all(
        [
            PreAuth(
                preauth_number="PA-GE-GOP-APPROVED",
                case_number="AB001",
                scenario_key="gop_approved",
                policy_id=chesly_policy.id,
                member_id=chesly.member_id,
                hospital_id="HSP006",
                hospital_name="Siloam Hospital Bali",
                requested_procedure="Inpatient admission",
                requested_amount=75_000_000,
                status=PreAuthStatus.APPROVED,
                approved_amount=75_000_000,
                validity_from=today,
                validity_to=today + timedelta(days=5),
                approved_at=datetime.combine(today, time(9, 0)),
                delivery_status="sent_to_hospital_admissions",
                current_stage="Guarantee Letter delivered to hospital admissions",
            ),
            PreAuth(
                preauth_number="PA-GE-GOP-PENDING",
                case_number="AB002",
                scenario_key="gop_pending",
                policy_id=chesly_policy.id,
                member_id=chesly.member_id,
                hospital_id="HSP006",
                hospital_name="Siloam Hospital Bali",
                requested_procedure="Inpatient discharge",
                requested_amount=75_000_000,
                status=PreAuthStatus.REQUESTED,
                approved_amount=0,
                pending_requirement="Final medical report from the attending physician",
                urgency="urgent_discharge",
                current_stage="Awaiting final medical report before discharge GOP assessment",
            ),
            PreAuth(
                preauth_number="PA-GE-SPT-ULTRASOUND",
                case_number="AB001",
                scenario_key="hospital_ultrasound_spt",
                policy_id=chesly_policy.id,
                member_id=chesly.member_id,
                hospital_id="HSP006",
                hospital_name="Siloam Hospital Bali",
                requested_procedure="Abdominal ultrasound",
                requested_amount=3_500_000,
                status=PreAuthStatus.REQUESTED,
                approved_amount=0,
                pending_requirement="SPT submission for abdominal ultrasound approval",
                current_stage="Awaiting SPT Form submission under the existing patient case",
                required_actions_json='["Submit the SPT Form from the Hospital Portal", "Include the clinical indication", "Include the estimated procedure cost", "Upload the form under the existing patient case"]',
            ),
        ]
    )

    received_at = datetime.combine(today, time(10, 15))
    db.add_all(
        [
            Document(
                related_entity_type="case",
                related_entity_id="AB001",
                document_type="updated_medical_report",
                status=DocumentStatus.RECEIVED,
                requested_date=today,
                received_date=today,
                received_at=received_at,
                requested_by="medical_assessor",
                member_id=chesly.member_id,
            ),
            Document(
                related_entity_type="case",
                related_entity_id="AB001",
                document_type="laboratory_results",
                status=DocumentStatus.RECEIVED,
                requested_date=today,
                received_date=today,
                received_at=received_at,
                requested_by="medical_assessor",
                member_id=chesly.member_id,
            ),
        ]
    )

    # Global Excel Cognify scenario 5: Sarah J claim rejection
    sarah = Member(
        member_id="MEM011",
        full_name="Sarah J",
        dob=d(1985, 5, 12),
        gender="female",
        mobile="081299900011",
        email="sarah.j.demo@example.com",
        address_line="Jl. Gatot Subroto No. 11",
        city="Jakarta",
        state="DKI Jakarta",
        pincode="12930",
        kyc_status=KycStatus.VERIFIED,
        health_card_number="8003456010",
        tpa_member_id="GE-8003456010",
        status=MemberStatus.ACTIVE,
    )
    db.add(sarah)
    db.flush()

    sarah_policy = Policy(
        policy_number="POL-GE-SARAH-001",
        product_name="Global Excel Individual Health Demo",
        product_code="GE-IND",
        policy_type=PolicyType.INDIVIDUAL,
        status=PolicyStatus.ACTIVE,
        start_date=today - timedelta(days=180),
        end_date=today + timedelta(days=185),
        renewal_date=today + timedelta(days=186),
        original_inception_date=today - timedelta(days=180),
        times_renewed=0,
        premium_amount=14_000_000,
        premium_frequency=PremiumFrequency.ANNUAL,
        premium_payment_status=PaymentStatus.PAID,
        last_premium_paid_date=today - timedelta(days=185),
        sum_insured=300_000_000,
        geographic_coverage="indonesia",
        co_pay_percent=10,
        tpa_name="Global Excel Indonesia",
        tpa_id="GEI001",
        tpa_helpline="1500-789",
        insurer_name="Global Excel Indonesia",
        branch_code="JKT-DEMO",
    )
    db.add(sarah_policy)
    db.flush()
    db.add(
        PolicyMember(
            policy_id=sarah_policy.id,
            member_id=sarah.member_id,
            role="primary",
            covered_from=sarah_policy.start_date,
            covered_to=sarah_policy.end_date,
            pre_existing_disease_declared=False,
        )
    )
    db.add(
        PolicyUtilization(
            policy_id=sarah_policy.id,
            policy_year=str(today.year),
            sum_insured_total=300_000_000,
            sum_insured_utilized=0,
            sum_insured_remaining=300_000_000,
            restoration_remaining=300_000_000,
        )
    )
    _add_standard_benefits(db, sarah_policy.id, 300_000_000)
    _add_standard_treatments(db, sarah_policy.id)
    _add_standard_exclusions(db, sarah_policy.id)
    _add_waiting_periods(db, sarah_policy.id)
    db.add(
        Exclusion(
            policy_id=sarah_policy.id,
            exclusion_code="EX-PED-001",
            description="Pre-existing conditions with documented symptom onset before coverage became effective",
            permanent=False,
        )
    )
    _link_policy_hospitals(db, sarah_policy.id)

    rejected_claim = Claim(
        claim_number="CLM-998823",
        policy_id=sarah_policy.id,
        member_id=sarah.member_id,
        claim_type=ClaimType.REIMBURSEMENT,
        status=ClaimStatus.REJECTED,
        hospital_name="Global Excel Demo Medical Centre",
        admission_date=today - timedelta(days=30),
        discharge_date=today - timedelta(days=27),
        diagnosis="Condition assessed as pre-existing",
        procedure_name="Medically necessary inpatient treatment",
        claimed_amount=48_000_000,
        approved_amount=0,
        deduction_amount=48_000_000,
        deduction_reasons="Claim excluded because the assessed condition is pre-existing under the current policy.",
        settlement_amount=0,
        current_stage="Rejected - policy exclusion applied",
        rejection_reason="Treatment was assessed as related to a pre-existing condition excluded under the current policy.",
        assessment_notes="The submitted medical report records related symptoms before policy coverage became effective. The assessment uses documented symptom onset, not the later diagnosis date alone.",
        coverage_basis="Pre-existing condition exclusion EX-PED-001",
        assigned_adjuster="Claims Medical Assessment Team",
    )
    db.add(rejected_claim)
    db.flush()
    db.add_all(
        [
            ClaimTimeline(
                claim_id=rejected_claim.id,
                status="submitted",
                stage="Claim and medical report received",
                occurred_at=datetime.combine(today - timedelta(days=20), time(10, 0)),
            ),
            ClaimTimeline(
                claim_id=rejected_claim.id,
                status="rejected",
                stage="Pre-existing condition exclusion applied after medical assessment",
                notes="Decision concerns policy coverage, not whether the treatment was medically necessary.",
                occurred_at=datetime.combine(today - timedelta(days=15), time(15, 30)),
            ),
        ]
    )


if __name__ == "__main__":
    seed()
