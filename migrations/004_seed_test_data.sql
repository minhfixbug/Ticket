-- ============================================
-- SEED: Test Data (Development Environment Only)
-- DO NOT RUN IN PRODUCTION
-- ============================================

-- Test Companies
INSERT INTO companies (id, name, address, contact_info, service_type) VALUES
(1, 'ABC Manufacturing', '123 Industrial Rd, District 7, HCMC', 'contact@abc.com', 'hardware'),
(2, 'XYZ Corp', '456 Business Ave, District 1, HCMC', 'info@xyz.com', 'software');

-- Test Users (password: Test@12345)
INSERT INTO users (id, company_id, email, password_hash, full_name, phone, role) VALUES
(1, 1, 'john@abc.com', '$2b$12$TestHashHere', 'John Doe', '0901234567', 'customer'),
(2, 2, 'jane@xyz.com', '$2b$12$TestHashHere', 'Jane Smith', '0912345678', 'customer'),
(10, 1, 'mike@service.com', '$2b$12$TestHashHere', 'Mike Tech', '0923456789', 'technician'),
(11, 2, 'sara@service.com', '$2b$12$TestHashHere', 'Sara Tech', '0934567890', 'technician'),
(20, 1, 'manager@service.com', '$2b$12$TestHashHere', 'Manager One', '0945678901', 'service_manager');

-- Test Tickets
INSERT INTO tickets (id, company_id, customer_id, category_id, assigned_to, subject, description, priority, status, location_address, site_area, contact_phone) VALUES
(1001, 1, 1, 2, NULL, 'CNC Machine Error', 'Machine shows E-501 error code', 'high', 'new', '123 Industrial Rd, Building A', 'Building A', '0901234567'),
(1002, 1, 1, 2, 10, 'Conveyor Belt Issue', 'Belt is slipping during operation', 'high', 'assigned', '123 Industrial Rd, Building B', 'Building B', '0901234567'),
(1003, 1, 1, 3, 10, 'Scheduled Maintenance', 'Monthly preventive checkup', 'medium', 'in_progress', '123 Industrial Rd, Building A', 'Building A', '0901234567'),
(1004, 2, 2, 1, 11, 'Emergency Shutdown', 'Production line stopped unexpectedly', 'critical', 'on_hold', '456 Business Ave, Floor 3', 'Floor 3', '0912345678'),
(1005, 1, 1, 6, 10, 'Technical Consultation', 'Need advice on equipment upgrade', 'low', 'closed', '123 Industrial Rd, Building A', 'Building A', '0901234567');