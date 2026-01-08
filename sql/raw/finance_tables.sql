-- Finance System Raw Tables
-- These tables store invoice and payment transaction data

CREATE TABLE IF NOT EXISTS raw.raw_finance_invoices (
    invoice_id VARCHAR(50) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    invoice_date DATE NOT NULL,
    due_date DATE NOT NULL,
    total_amount DECIMAL(12,2) NOT NULL,
    status VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_finance_invoices_date ON raw.raw_finance_invoices(invoice_date DESC);
CREATE INDEX idx_raw_finance_invoices_customer ON raw.raw_finance_invoices(customer_id);
CREATE INDEX idx_raw_finance_invoices_status ON raw.raw_finance_invoices(status);

CREATE TABLE IF NOT EXISTS raw.raw_finance_payments (
    payment_id VARCHAR(50) PRIMARY KEY,
    invoice_id VARCHAR(50) NOT NULL,
    payment_date DATE NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    payment_method VARCHAR(50) NOT NULL,
    transaction_id VARCHAR(100),
    created_at TIMESTAMP NOT NULL,
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_finance_payments_date ON raw.raw_finance_payments(payment_date DESC);
CREATE INDEX idx_raw_finance_payments_invoice ON raw.raw_finance_payments(invoice_id);
CREATE INDEX idx_raw_finance_payments_method ON raw.raw_finance_payments(payment_method);

COMMENT ON TABLE raw.raw_finance_invoices IS 'Customer invoices with billing details';
COMMENT ON TABLE raw.raw_finance_payments IS 'Payment transactions linked to invoices';
