package com.example.ch_admin;

import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import com.google.android.material.dialog.MaterialAlertDialogBuilder;
import com.google.android.material.snackbar.Snackbar;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

public class LoansFragment extends Fragment implements LoanAdapter.OnLoanActionListener {

    private enum Filter { ALL, PENDING, APPROVED, ACTIVE }

    private final List<Loan> allLoans = new ArrayList<>();
    private Filter currentFilter = Filter.PENDING;

    private LoanAdapter adapter;
    private RecyclerView rvLoans;
    private TextView tvSectionTitle, tvViewAll, tvEmpty;
    private TextView pendingInt, approvedInt, activeInt;
    private View pendingChip, approvedChip, activeChip;

    @Override
    public View onCreateView(LayoutInflater inflater, ViewGroup container,
                             Bundle savedInstanceState) {
        return inflater.inflate(R.layout.fragment_loans, container, false);
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);

        rvLoans = view.findViewById(R.id.rvLoans);
        tvSectionTitle = view.findViewById(R.id.tvSectionTitle);
        tvViewAll = view.findViewById(R.id.tvViewAll);
        tvEmpty = view.findViewById(R.id.tvEmpty);
        pendingInt = view.findViewById(R.id.pendingInt);
        approvedInt = view.findViewById(R.id.approvedInt);
        activeInt = view.findViewById(R.id.activeInt);
        pendingChip = view.findViewById(R.id.pendingChip);
        approvedChip = view.findViewById(R.id.approvedChip);
        activeChip = view.findViewById(R.id.activeChip);

        adapter = new LoanAdapter(this);
        rvLoans.setLayoutManager(new LinearLayoutManager(requireContext()));
        rvLoans.setAdapter(adapter);

        pendingChip.setOnClickListener(v -> setFilter(Filter.PENDING));
        approvedChip.setOnClickListener(v -> setFilter(Filter.APPROVED));
        activeChip.setOnClickListener(v -> setFilter(Filter.ACTIVE));
        tvViewAll.setOnClickListener(v -> setFilter(Filter.ALL));

        loadLoans();
        refresh();
    }

    // ---------- Data ----------

    /** Replace with your API / database call. */
    private void loadLoans() {
        long day = 24L * 60 * 60 * 1000;
        long now = System.currentTimeMillis();
        allLoans.clear();
        allLoans.add(new Loan(1, "John Doe", 10000, "Business capital", now - day, Loan.Status.PENDING));
        allLoans.add(new Loan(2, "Mary Wanjiku", 25000, "School fees", now - 2 * day, Loan.Status.PENDING));
        allLoans.add(new Loan(3, "Peter Otieno", 5000, "Medical bills", now - 5 * day, Loan.Status.APPROVED));
        allLoans.add(new Loan(4, "Grace Achieng", 40000, "Buy dairy cow", now - 20 * day, Loan.Status.ACTIVE));
        allLoans.add(new Loan(5, "Samuel Kiptoo", 15000, "Stock for shop", now - 30 * day, Loan.Status.ACTIVE));
    }

    // ---------- Filtering / UI ----------

    private void setFilter(Filter filter) {
        currentFilter = filter;
        refresh();
    }

    private void refresh() {
        // Counts always reflect the full list
        pendingInt.setText(String.valueOf(count(Loan.Status.PENDING)));
        approvedInt.setText(String.valueOf(count(Loan.Status.APPROVED)));
        activeInt.setText(String.valueOf(count(Loan.Status.ACTIVE)));

        // Chip selection state
        pendingChip.setSelected(currentFilter == Filter.PENDING);
        approvedChip.setSelected(currentFilter == Filter.APPROVED);
        activeChip.setSelected(currentFilter == Filter.ACTIVE);

        // Title + "View all" visibility
        tvSectionTitle.setText(titleFor(currentFilter));
        tvViewAll.setVisibility(currentFilter == Filter.ALL ? View.GONE : View.VISIBLE);

        // List
        List<Loan> filtered = new ArrayList<>();
        for (Loan loan : allLoans) {
            if (matches(loan)) filtered.add(loan);
        }
        adapter.submitList(filtered);

        boolean empty = filtered.isEmpty();
        tvEmpty.setVisibility(empty ? View.VISIBLE : View.GONE);
        rvLoans.setVisibility(empty ? View.INVISIBLE : View.VISIBLE);
    }

    private boolean matches(Loan loan) {
        switch (currentFilter) {
            case PENDING:  return loan.getStatus() == Loan.Status.PENDING;
            case APPROVED: return loan.getStatus() == Loan.Status.APPROVED;
            case ACTIVE:   return loan.getStatus() == Loan.Status.ACTIVE;
            default:       return loan.getStatus() != Loan.Status.REJECTED;
        }
    }

    private int count(Loan.Status status) {
        int n = 0;
        for (Loan l : allLoans) if (l.getStatus() == status) n++;
        return n;
    }

    private String titleFor(Filter f) {
        switch (f) {
            case APPROVED: return "Approved loans";
            case ACTIVE:   return "Active loans";
            case ALL:      return "All loans";
            default:       return getString(R.string.pending_loan);
        }
    }

    // ---------- Actions ----------

    @Override
    public void onApprove(Loan loan) {
        updateStatus(loan, Loan.Status.APPROVED);
        // TODO: persist to backend
        showMessage(loan.getMemberName() + "'s loan approved");
    }

    @Override
    public void onReject(Loan loan) {
        new MaterialAlertDialogBuilder(requireContext())
                .setTitle("Reject loan?")
                .setMessage("Reject " + loan.getMemberName() + "'s request for KSh "
                        + String.format("%,.0f", loan.getAmount()) + "?")
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Reject", (d, w) -> {
                    updateStatus(loan, Loan.Status.REJECTED);
                    // TODO: persist to backend
                    showMessage(loan.getMemberName() + "'s loan rejected");
                })
                .show();
    }

    private void updateStatus(Loan loan, Loan.Status newStatus) {
        for (int i = 0; i < allLoans.size(); i++) {
            if (allLoans.get(i).getId() == loan.getId()) {
                allLoans.set(i, allLoans.get(i).withStatus(newStatus));
                break;
            }
        }
        refresh();
    }

    private void showMessage(String msg) {
        if (getView() != null) Snackbar.make(getView(), msg, Snackbar.LENGTH_SHORT).show();
    }
}