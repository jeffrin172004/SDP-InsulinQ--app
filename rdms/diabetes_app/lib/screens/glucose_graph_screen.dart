// lib/screens/glucose_graph_screen.dart
import 'package:flutter/material.dart';
import 'package:fl_chart/fl_chart.dart';
import 'package:provider/provider.dart';
import '../providers/glucose_provider.dart';
import '../models/cgm_reading.dart';

class GlucoseGraphScreen extends StatefulWidget {
  const GlucoseGraphScreen({super.key});
  @override
  State<GlucoseGraphScreen> createState() => _GlucoseGraphScreenState();
}

class _GlucoseGraphScreenState extends State<GlucoseGraphScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabs;

  @override
  void initState() {
    super.initState();
    _tabs = TabController(length: 2, vsync: this);
    final p = context.read<GlucoseProvider>();
    p.loadGraphData(period: '24h');
    p.loadGraphData(period: '7d');
  }

  @override
  void dispose() {
    _tabs.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Glucose Trends'),
        bottom: TabBar(
          controller: _tabs,
          labelColor: Colors.white,
          indicatorColor: Colors.white,
          tabs: const [Tab(text: '24 Hours'), Tab(text: '7 Days')],
        ),
      ),
      body: Consumer<GlucoseProvider>(
        builder: (context, provider, _) => TabBarView(
          controller: _tabs,
          children: [
            _buildGraphTab(provider.readings24h, '24h'),
            _buildGraphTab(provider.readings7d, '7d'),
          ],
        ),
      ),
    );
  }

  Widget _buildGraphTab(List<CGMReading> readings, String period) {
    if (readings.isEmpty) {
      return const Center(child: Text('No data available yet.\nPull to refresh.', textAlign: TextAlign.center));
    }

    // Time in range
    final total = readings.length;
    final inRange = readings.where((r) => r.isInRange).length;
    final hypo = readings.where((r) => r.isHypo).length;
    final hyper = readings.where((r) => !r.isInRange && !r.isHypo).length;
    final inRangePct = total > 0 ? (inRange / total * 100).toStringAsFixed(1) : '0';

    final spots = readings.asMap().entries
        .map((e) => FlSpot(e.key.toDouble(), e.value.glucoseValue))
        .toList();

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(children: [
        // Stats row
        Row(children: [
          _statChip('$inRangePct%', 'In Range', const Color(0xFF1E8449)),
          const SizedBox(width: 8),
          _statChip('$hypo', 'Hypo', Colors.red),
          const SizedBox(width: 8),
          _statChip('$hyper', 'Hyper', Colors.orange),
        ]),
        const SizedBox(height: 16),

        // Chart
        Card(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          elevation: 3,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(8, 20, 16, 12),
            child: SizedBox(
              height: 260,
              child: LineChart(LineChartData(
                minY: 40, maxY: 350,
                lineBarsData: [LineChartBarData(
                  spots: spots,
                  isCurved: true,
                  color: const Color(0xFF2E86C1),
                  barWidth: 2,
                  dotData: FlDotData(show: readings.length < 50),
                  belowBarData: BarAreaData(
                    show: true,
                    color: const Color(0xFF2E86C1).withOpacity(0.1),
                  ),
                )],
                extraLinesData: ExtraLinesData(horizontalLines: [
                  HorizontalLine(y: 70,  color: Colors.red.withOpacity(0.6),    strokeWidth: 1.5, dashArray: [6, 4]),
                  HorizontalLine(y: 180, color: Colors.orange.withOpacity(0.6), strokeWidth: 1.5, dashArray: [6, 4]),
                ]),
                gridData: FlGridData(
                  show: true,
                  horizontalInterval: 50,
                  getDrawingHorizontalLine: (_) => FlLine(color: Colors.grey.shade200, strokeWidth: 1),
                  drawVerticalLine: false,
                ),
                titlesData: FlTitlesData(
                  leftTitles: AxisTitles(sideTitles: SideTitles(
                    showTitles: true,
                    reservedSize: 40,
                    interval: 50,
                    getTitlesWidget: (v, _) => Text(v.toInt().toString(), style: const TextStyle(fontSize: 10, color: Colors.grey)),
                  )),
                  bottomTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
                  topTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
                  rightTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
                ),
                borderData: FlBorderData(show: false),
              )),
            ),
          ),
        ),

        const SizedBox(height: 12),
        // Legend
        Row(mainAxisAlignment: MainAxisAlignment.center, children: [
          _legend(const Color(0xFF2E86C1), 'Glucose'),
          const SizedBox(width: 20),
          _legend(Colors.red, 'Hypo < 70'),
          const SizedBox(width: 20),
          _legend(Colors.orange, 'Hyper > 180'),
        ]),
      ]),
    );
  }

  Widget _statChip(String value, String label, Color color) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 12),
        decoration: BoxDecoration(
          color: color.withOpacity(0.1),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: color.withOpacity(0.3)),
        ),
        child: Column(children: [
          Text(value, style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: color)),
          Text(label, style: TextStyle(fontSize: 11, color: color.withOpacity(0.8))),
        ]),
      ),
    );
  }

  Widget _legend(Color color, String label) {
    return Row(mainAxisSize: MainAxisSize.min, children: [
      Container(width: 12, height: 12, decoration: BoxDecoration(color: color, shape: BoxShape.circle)),
      const SizedBox(width: 4),
      Text(label, style: const TextStyle(fontSize: 12, color: Colors.grey)),
    ]);
  }
}
