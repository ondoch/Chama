package com.example.ch_admin;

import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.DiffUtil;
import androidx.recyclerview.widget.ListAdapter;
import androidx.recyclerview.widget.RecyclerView;

import com.google.android.material.button.MaterialButton;

import java.text.NumberFormat;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

public class LoanAdapter extends ListAdapter<Loan, LoanAdapter.LoanViewHolder> {

    public interface OnLoanActionListener {
        void onApprove(Loan loan);
        void onReject(Loan loan);
    }

    private final OnLoanActionListener listener;

    public LoanAdapter(OnLoanActionListener listener) {
        super(DIFF);
        this.listener = listener;
        setHasStableIds(false);
    }

    private static final DiffUtil.ItemCallback<Loan> DIFF = new DiffUtil.ItemCallback<Loan>() {
        @Override
        public boolean areItemsTheSame(@NonNull Loan a, @NonNull Loan b) {
            return a.getId() == b.getId();
        }

        @Override
        public boolean areContentsTheSame(@NonNull Loan a, @NonNull Loan b) {
            return a.equals(b);
        }
    };

    @NonNull
    @Override
    public LoanViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View v = LayoutInflater.from(parent.getContext())
                .inflate(R.layout.item_loan, parent, false);
        return new LoanViewHolder(v);
    }

    @Override
    public void onBindViewHolder(@NonNull LoanViewHolder holder, int position) {
        holder.bind(getItem(position), listener);
    }

    static class LoanViewHolder extends RecyclerView.ViewHolder {
        private static final SimpleDateFormat DATE_FORMAT =
                new SimpleDateFormat("MMM d, yyyy", Locale.getDefault());
        private static final NumberFormat AMOUNT_FORMAT =
                NumberFormat.getIntegerInstance(Locale.getDefault());

        private final TextView tvInitials, tvName, tvAmount, tvReason, tvDate;
        private final View divider, actionsRow;
        private final MaterialButton approve, reject;

        LoanViewHolder(@NonNull View itemView) {
            super(itemView);
            tvInitials = itemView.findViewById(R.id.tvInitials);
            tvName = itemView.findViewById(R.id.tvName);
            tvAmount = itemView.findViewById(R.id.tvAmount);
            tvReason = itemView.findViewById(R.id.tvReason);
            tvDate = itemView.findViewById(R.id.tvDate);
            divider = itemView.findViewById(R.id.divider);
            actionsRow = itemView.findViewById(R.id.actionsRow);
            approve = itemView.findViewById(R.id.approve);
            reject = itemView.findViewById(R.id.reject);
        }

        void bind(Loan loan, OnLoanActionListener listener) {
            tvInitials.setText(initialsOf(loan.getMemberName()));
            tvName.setText(loan.getMemberName());
            tvAmount.setText("KSh " + AMOUNT_FORMAT.format(loan.getAmount()));
            tvReason.setText(loan.getReason());
            tvDate.setText(DATE_FORMAT.format(new Date(loan.getDateMillis())));

            // Approve/reject only make sense for pending loans
            boolean pending = loan.getStatus() == Loan.Status.PENDING;
            int vis = pending ? View.VISIBLE : View.GONE;
            divider.setVisibility(vis);
            actionsRow.setVisibility(vis);

            approve.setOnClickListener(v -> {
                if (listener != null) listener.onApprove(loan);
            });
            reject.setOnClickListener(v -> {
                if (listener != null) listener.onReject(loan);
            });
        }

        private static String initialsOf(String name) {
            if (name == null || name.trim().isEmpty()) return "?";
            String[] parts = name.trim().split("\\s+");
            String first = parts[0].substring(0, 1);
            String second = parts.length > 1 ? parts[parts.length - 1].substring(0, 1) : "";
            return (first + second).toUpperCase(Locale.getDefault());
        }
    }
}