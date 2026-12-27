package com.example.ch_admin;

import android.graphics.Color;
import android.os.Bundle;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ArrayAdapter;
import android.widget.Spinner;

import androidx.annotation.ColorRes;
import androidx.annotation.DrawableRes;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.core.content.ContextCompat;
import androidx.fragment.app.Fragment;

import com.github.mikephil.charting.charts.LineChart;
import com.github.mikephil.charting.components.XAxis;
import com.github.mikephil.charting.components.YAxis;
import com.github.mikephil.charting.data.Entry;
import com.github.mikephil.charting.data.LineData;
import com.github.mikephil.charting.data.LineDataSet;
import com.github.mikephil.charting.formatter.IndexAxisValueFormatter;
import com.github.mikephil.charting.formatter.ValueFormatter;

import java.util.ArrayList;
import java.util.List;

public class FinanceFragment extends Fragment {

    private LineChart lineChart;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater,
                             @Nullable ViewGroup container,
                             @Nullable Bundle savedInstanceState) {
        return inflater.inflate(R.layout.fragment_finance, container, false);
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);

        lineChart = view.findViewById(R.id.lineChart);
        Spinner spinner = view.findViewById(R.id.spinnerPeriod);

        setUpPeriodSpinner(spinner);
        setUpChart();
    }

    private void setUpPeriodSpinner(Spinner spinner) {
        String[] periods = {"This month", "Last month", "Last 3 months", "This year"};
        spinner.setAdapter(new ArrayAdapter<>(requireContext(),
                android.R.layout.simple_spinner_dropdown_item, periods));
    }

    private void setUpChart() {
        String[] labels = {"Aug 1", "Aug 7", "Aug 14", "Aug 21", "Aug 28", "Aug 31"};
        float[] contributions = {11000, 18000, 22000, 27000, 25000, 30000};
        float[] loans = {3000, 7000, 4000, 12000, 8000, 20000};

        LineDataSet contribSet = buildDataSet(contributions, "Contributions",
                R.color.purple, R.drawable.fade_purple);
        LineDataSet loanSet = buildDataSet(loans, "Loans",
                R.color.green, R.drawable.fade_green);
        lineChart.setData(new LineData(contribSet, loanSet));

        lineChart.getDescription().setEnabled(false);
        lineChart.getLegend().setEnabled(false);
        lineChart.setTouchEnabled(true);
        lineChart.setScaleEnabled(false);
        lineChart.setExtraBottomOffset(6f);

        XAxis x = lineChart.getXAxis();
        x.setPosition(XAxis.XAxisPosition.BOTTOM);
        x.setValueFormatter(new IndexAxisValueFormatter(labels));
        x.setGranularity(1f);
        x.setDrawGridLines(false);
        x.setAxisLineColor(Color.TRANSPARENT);
        x.setTextSize(10f);

        lineChart.getAxisRight().setEnabled(false);
        YAxis y = lineChart.getAxisLeft();
        y.setAxisMinimum(0f);
        y.setAxisMaximum(35000f);
        y.setLabelCount(5, true);
        y.setDrawAxisLine(false);
        y.setGridColor(Color.parseColor("#ECE9FA"));
        y.setValueFormatter(new ValueFormatter() {
            @Override
            public String getFormattedValue(float value) {
                return value == 0 ? "0" : (int) (value / 1000) + "K";
            }
        });

        lineChart.animateX(700);
        lineChart.invalidate();
    }

    private LineDataSet buildDataSet(float[] values, String label,
                                     @ColorRes int colorRes, @DrawableRes int fadRes) {
        List<Entry> entries = new ArrayList<>();
        for (int i = 0; i < values.length; i++) entries.add(new Entry(i, values[i]));

        int color = ContextCompat.getColor(requireContext(), colorRes);
        LineDataSet set = new LineDataSet(entries, label);
        set.setColor(color);
        set.setLineWidth(2.5f);
        set.setMode(LineDataSet.Mode.CUBIC_BEZIER);
        set.setDrawValues(false);
        set.setDrawCircles(true);
        set.setCircleColor(color);
        set.setCircleRadius(3.5f);
        set.setDrawCircleHole(true);
        set.setCircleHoleColor(Color.WHITE);
        set.setCircleHoleRadius(1.8f);
        set.setDrawFilled(true);
        set.setFillDrawable(ContextCompat.getDrawable(requireContext(), fadRes));
        set.setHighLightColor(color);
        return set;
    }
}
