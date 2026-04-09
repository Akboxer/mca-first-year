-- ============================================================
--  EduReach — Seed Data
--  Run AFTER schema.sql
-- ============================================================

USE edureach_faq;

-- ────────────────────────────────────────────────────────────
--  DEFAULT SUPER ADMIN
--  password = Admin@1234  (bcrypt hash)
-- ────────────────────────────────────────────────────────────
INSERT INTO admins (name, email, password_hash, role) VALUES
('Admin User',
 'admin@edureachinstitute.com',
 '$2b$12$K8FhIzZnOHLTWnr3JG5yXuQs6LGvMq7ZNkypX1T5oAFWm9RlO8y7K',
 'super')
ON DUPLICATE KEY UPDATE id=id;

-- ────────────────────────────────────────────────────────────
--  CATEGORIES
-- ────────────────────────────────────────────────────────────
INSERT INTO categories (name, slug, icon, sort_order, created_by) VALUES
('Admissions & Enrollment',    'admissions', '📋', 1, 1),
('Fee Structure & Payments',   'fees',       '💰', 2, 1),
('Courses & Curriculum',       'courses',    '📚', 3, 1),
('Batch Schedule & Timings',   'schedule',   '🕐', 4, 1),
('Faculty & Teaching Staff',   'faculty',    '👨‍🏫', 5, 1),
('Tests, Exams & Results',     'exams',      '📊', 6, 1),
('Facilities & Infrastructure','facilities', '🏫', 7, 1)
ON DUPLICATE KEY UPDATE id=id;

-- ────────────────────────────────────────────────────────────
--  Q&A PAIRS
-- ────────────────────────────────────────────────────────────

-- ── ADMISSIONS (category_id = 1)
INSERT INTO qa_pairs (category_id, question, answer, tags, status, sort_order, created_by) VALUES

(1, 'What is the eligibility criteria for admission?',
'Students who have passed Class 10 (for Class 11/12 programs) or Class 12 (for entrance exam prep courses) with a minimum of 55% marks are eligible to apply. Students with lower percentages may also apply but will be assessed through our entrance test.',
'eligibility,admission,criteria', 'live', 1, 1),

(1, 'How can I apply for admission?',
'You can apply for admission by visiting our institute directly, filling out the physical form at the reception desk, or downloading the form from our website. Completed forms along with required documents can be submitted to our admissions office between 9 AM and 5 PM on working days.',
'apply,admission,form,process', 'live', 2, 1),

(1, 'What documents are required for admission?',
'Required documents include: (1) Mark sheet of last qualifying exam, (2) Transfer Certificate from previous school, (3) Aadhar Card (student and parent), (4) 4 recent passport-size photographs, (5) Caste certificate (if applicable for scholarship).',
'documents,admission,required', 'live', 3, 1),

(1, 'What is the last date for admission?',
'Admissions for the current academic session are open until seats are available. Early registration is highly recommended as seats fill up quickly. New batches start on the 1st and 15th of each month. Contact our front desk for the latest batch availability.',
'last date,deadline,admission,batch', 'live', 4, 1),

-- ── FEES (category_id = 2)
(2, 'What is the total fee structure?',
'The fee structure varies by course and duration. For example: JEE/NEET Foundation (1 year) — ₹65,000; Board Exam Preparation — ₹40,000; Crash Courses (2–3 months) — ₹18,000–₹25,000. Study material, test series, and doubt sessions are included. Contact admissions for exact fees for your chosen course.',
'fee,cost,price,structure', 'live', 1, 1),

(2, 'Can I pay fees in installments?',
'Yes, we offer a flexible installment plan. Fees can typically be paid in 3 to 4 installments over the course duration. A down payment of ₹10,000–₹15,000 is required at the time of enrollment. Post-dated cheques are also accepted. Please speak with our fee counsellor for a customized plan.',
'installment,emi,payment,fee', 'live', 2, 1),

(2, 'Are scholarships available?',
'Yes! We offer merit-based scholarships ranging from 10% to 100% waiver depending on your performance in our scholarship test (ERAT - EduReach Aptitude Test). Top scorers from board exams, olympiad winners, and economically weaker section students may also qualify for additional financial support.',
'scholarship,discount,merit,waiver', 'live', 3, 1),

(2, 'What is the fee refund policy?',
'If a student withdraws within 7 days of enrollment, 80% of the tuition fee is refunded (after deducting registration and material charges). No refund is applicable after 7 days from the date of enrollment. Refunds are processed within 15 working days via NEFT/bank transfer.',
'refund,withdrawal,cancellation', 'live', 4, 1),

-- ── COURSES (category_id = 3)
(3, 'What courses does the institute offer?',
'We offer a wide range of courses: (1) JEE Main & Advanced preparation, (2) NEET (Medical) preparation, (3) Class 11 & 12 Board exam coaching, (4) Foundation courses for Class 8, 9, 10, (5) Short-term crash courses, (6) Online live classes, and (7) Weekend batches for school-going students.',
'courses,jee,neet,board,programs', 'live', 1, 1),

(3, 'How long are the courses?',
'Course durations vary: Foundation programs (Class 8–10) run for a full academic year. JEE/NEET preparation runs for 1 to 2 years. Board exam courses run for 10 to 12 months. Crash courses are 2 to 3 months. All courses include doubt-clearing sessions and regular mock tests.',
'duration,course length,time', 'live', 2, 1),

(3, 'Is study material provided by the institute?',
'Yes, comprehensive study material is provided to all enrolled students. This includes topic-wise theory booklets, solved examples, exercise sheets, previous year question papers, and a full mock test series. All material is prepared by our expert faculty team and updated annually.',
'material,books,study material,notes', 'live', 3, 1),

(3, 'Are online classes available?',
'Yes, we offer live interactive online classes through our digital learning platform. Online students get access to recorded lectures, digital study material, online test series, and live doubt-clearing sessions with faculty. The platform is accessible on mobile, tablet, and desktop.',
'online,digital,remote,live classes', 'live', 4, 1),

-- ── SCHEDULE (category_id = 4)
(4, 'What are the batch timings?',
'We run multiple batches throughout the day to suit different schedules: Morning Batch — 7:00 AM to 10:00 AM; Afternoon Batch — 12:00 PM to 3:00 PM; Evening Batch — 5:00 PM to 8:00 PM; Weekend Batch — Saturday & Sunday, 9:00 AM to 1:00 PM. Exact timings may vary by course and grade.',
'timing,batch,schedule,time', 'live', 1, 1),

(4, 'How many students are there in each batch?',
'To maintain quality and ensure individual attention, each batch is limited to a maximum of 35 students. Special small-group batches of 15 students are available for advanced or personalized coaching at an additional cost.',
'batch size,students,seats', 'live', 2, 1),

(4, 'Can I change my batch after enrollment?',
'Yes, batch changes are allowed subject to availability in the desired time slot. You need to submit a written request at the admin office. One batch change is permitted free of charge within the first 30 days of enrollment. Subsequent changes may involve a nominal administrative fee.',
'batch change,transfer,timing change', 'live', 3, 1),

(4, 'What are the institute holidays?',
'The institute observes all major national and state government holidays. Additionally, we have a brief Diwali break (4–5 days) and Holi break (1–2 days). A detailed academic calendar with all holiday dates is provided to students at the time of enrollment and is also available at the front desk.',
'holidays,vacation,calendar,breaks', 'live', 4, 1),

-- ── FACULTY (category_id = 5)
(5, 'What are the qualifications of the faculty?',
'Our faculty team consists of highly experienced educators. Subject teachers typically hold M.Sc., B.Tech, MBBS, or equivalent post-graduate degrees from premier institutions. Many of our faculty members have 10+ years of teaching experience and have been associated with top coaching institutes across India.',
'faculty,qualification,teachers,experience', 'live', 1, 1),

(5, 'Can students contact faculty for doubt resolution?',
'Yes, dedicated doubt-clearing sessions are held daily from 4:00 PM to 5:00 PM on weekdays. Students can also raise doubts during class or book a 1-on-1 doubt session with faculty (available by appointment). Online students can use the doubt portal on our learning platform.',
'doubt,faculty contact,sessions,help', 'live', 2, 1),

(5, 'Are there any guest lectures or seminars?',
'Yes, we regularly organize guest lectures, career counselling sessions, and motivational seminars by industry experts, IIT/AIIMS alumni, and subject matter specialists. These sessions are mandatory for enrolled students and are scheduled approximately once a month at no additional cost.',
'guest lecture,seminar,events,career', 'live', 3, 1),

-- ── EXAMS (category_id = 6)
(6, 'How often are tests conducted?',
'We follow a structured assessment schedule: Weekly Unit Tests (every Saturday), Monthly Chapter Tests (covering topics from the past month), Quarterly Mock Exams (full syllabus), and Full-length Mock Tests in the final 2–3 months before board/competitive exams. All tests are designed as per the latest exam pattern.',
'tests,exams,frequency,assessment', 'live', 1, 1),

(6, 'When will test results be declared?',
'Unit test results are declared within 3 working days. Chapter test and mock exam results are declared within 7 working days. Results are shared individually and also uploaded to our student portal. A performance analysis report is provided with each result.',
'result,marks,declaration,report', 'live', 2, 1),

(6, 'Is there a separate test series available?',
'Yes, we offer a comprehensive All-India Mock Test Series for JEE and NEET aspirants. The series includes 20+ full-length mock tests, 50+ chapter-wise tests, and previous year papers with detailed solutions. The test series is available for enrolled and external students for ₹8,000.',
'test series,mock test,practice,JEE,NEET', 'live', 3, 1),

(6, 'How is student performance tracked?',
'Each student has an individual performance dashboard on our portal that tracks scores across all tests, attendance, and improvement trends. Monthly parent-teacher meetings (PTMs) are conducted to discuss progress. Students with declining performance are offered additional mentoring support.',
'performance,tracking,PTM,progress,attendance', 'live', 4, 1),

-- ── FACILITIES (category_id = 7)
(7, 'Is there a library facility at the institute?',
'Yes, we have a well-stocked library with reference books, previous years question papers, journals, and digital resources. The library is open Monday to Saturday, 8:00 AM to 7:00 PM. Students can borrow up to 2 books at a time. The library also has 10 computer terminals with internet access.',
'library,books,resources', 'live', 1, 1),

(7, 'Does the institute provide transport facilities?',
'Yes, we have a dedicated transport service covering major areas of the city. Transportation is available on a term-wise subscription basis at an additional fee. Routes and pickup/drop points are available at the admin office. Parents can track the bus in real-time through our school bus app.',
'transport,bus,pickup,drop', 'live', 2, 1),

(7, 'Is hostel accommodation available?',
'Yes, we have separate hostel facilities for boys and girls in close proximity to the institute. Rooms are available in double and triple occupancy. The monthly hostel fee includes accommodation, meals (3 times a day), Wi-Fi, and laundry. Contact the hostel warden for availability and booking.',
'hostel,accommodation,girls,boys,rooms', 'live', 3, 1),

(7, 'Is there a canteen on campus?',
'Yes, we have a hygienic and affordable canteen on campus that serves breakfast, lunch, and evening snacks. The menu is nutritionally balanced and reviewed periodically. Canteen tokens are available at the front desk.',
'canteen,food,meals,campus', 'live', 4, 1);

-- ────────────────────────────────────────────────────────────
--  SAMPLE PENDING QUERIES
-- ────────────────────────────────────────────────────────────
INSERT INTO pending_queries
  (student_name, contact, category_hint, query_text, status, priority, submitted_at)
VALUES
('Rajesh Sharma',  '9876543210',           'Hostel',    'Do you provide hostel facility for girls? What is the monthly cost including food? Is warden available at night?',            'new',       'high',   NOW() - INTERVAL 2 HOUR),
('Priya Agarwal',  'priya.agarwal@gmail.com', 'Fee',    'Is there any sibling discount available? My brother is already enrolled in JEE batch. Can we get a discount on my admission?', 'new',   'medium', NOW() - INTERVAL 5 HOUR),
('Mohit Kumar',    '9999988888',           'Administration', 'My student ID card was lost. How can I get a duplicate ID card? Is there any fee for duplicate card?',                  'new',   'low',    NOW() - INTERVAL 1 DAY),
('Sunita Gupta',   'sunita.g@yahoo.com',   'Courses',   'I enrolled in JEE track but now want to switch to NEET. Can I switch mid-session? Will I have to pay extra fees?',           'new',   'medium', NOW() - INTERVAL 1 DAY);
