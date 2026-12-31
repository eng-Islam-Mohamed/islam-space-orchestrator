import 'weather.dart';

void right(bool value) {
  if (!value) throw 'wrong';
}

void main() {
  final weather = Weather([-5, -2, -8]);
  right(weather.average() == -5);
  right(weather.warmest() == -2);
  right(weather.toFahrenheit(100) == 212);
  right(Weather([]).average() == 0);
  right(weather.load('none').days.isEmpty);
  right(weather.isFreezing(0));
  print('RIGHT');
}
