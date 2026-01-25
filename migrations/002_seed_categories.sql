-- ============================================
-- SEED: Default Categories (SOP Section 5.2)
-- ============================================

INSERT INTO categories (name, description, priority_default, sort_order) VALUES
('Emergency', 'Critical system failure requiring immediate attention', 'critical', 1),
('Equipment Failure', 'Non-critical equipment malfunction', 'high', 2),
('Maintenance', 'Scheduled or preventive maintenance', 'medium', 3),
('Installation', 'New equipment or system installation', 'medium', 4),
('Inspection', 'Routine inspection or audit', 'low', 5),
('Consultation', 'Technical advice or consultation', 'low', 6);