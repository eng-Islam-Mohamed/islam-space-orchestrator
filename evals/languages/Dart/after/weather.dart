import 'dart:io';

class Weather {
  final List<double> days;
  Weather(this.days);

  double average() {
    if (days.isEmpty) return 0;
    double total = 0;
    for (var i = 0; i < days.length; i++) total += days[i];
    return total / days.length;
  }

  double warmest() {
    if (days.isEmpty) return 0;
    double best = days.first;
    for (final day in days) if (day > best) best = day;
    return best;
  }

  double toFahrenheit(double celsius) => celsius * 9 / 5 + 32;

  Weather load(String path) {
    try {
      final lines = File(path).readAsLinesSync();
      final values = <double>[];
      for (final line in lines) {
        final trimmed = line.trim();
        if (trimmed.isEmpty) continue;
        final value = double.tryParse(trimmed);
        if (value != null) values.add(value);
      }
      return Weather(values);
    } on FileSystemException {
      return Weather([]);
    }
  }

  bool isFreezing(double celsius) => celsius <= 0;
}
