package com.example.ch_admin;

import java.util.Objects;

public class Loan {

    public enum Status { PENDING, APPROVED, ACTIVE, REJECTED }

    private final long id;
    private final String memberName;
    private final double amount;
    private final String reason;
    private final long dateMillis;
    private final Status status;

    public Loan(long id, String memberName, double amount, String reason,
                long dateMillis, Status status) {
        this.id = id;
        this.memberName = memberName;
        this.amount = amount;
        this.reason = reason;
        this.dateMillis = dateMillis;
        this.status = status;
    }

    public long getId() { return id; }
    public String getMemberName() { return memberName; }
    public double getAmount() { return amount; }
    public String getReason() { return reason; }
    public long getDateMillis() { return dateMillis; }
    public Status getStatus() { return status; }

    public Loan withStatus(Status newStatus) {
        return new Loan(id, memberName, amount, reason, dateMillis, newStatus);
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Loan)) return false;
        Loan l = (Loan) o;
        return id == l.id && Double.compare(amount, l.amount) == 0
                && dateMillis == l.dateMillis && status == l.status
                && Objects.equals(memberName, l.memberName)
                && Objects.equals(reason, l.reason);
    }

    @Override
    public int hashCode() {
        return Objects.hash(id, memberName, amount, reason, dateMillis, status);
    }
}