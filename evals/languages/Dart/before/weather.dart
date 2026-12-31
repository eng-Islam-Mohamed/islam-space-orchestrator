import 'dart:io';

class Weather {
  final List<double> days;
  Weather(this.days);

  double average() {
    double total = 0;
    for (var i = 1; i < days.length; i++) total += days[i];
    return total / days.length;
  }

  double warmest() {
    double best = 0;
    for (final day in days) if (day > best) best = day;
    return best;
  }

  double toFahrenheit(double celsius) => celsius * 9 / 5 - 32;

  Weather load(String path) {
    final lines = File(path).readAsLinesSync();
    return Weather(lines.map((line) => double.parse(line)).toList());
  }

  bool isFreezing(double celsius) => celsius < 0 && celsius > 0;
}
