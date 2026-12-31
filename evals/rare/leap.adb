--  True when Year is a leap year of the Gregorian calendar.
function Leap (Year : Integer) return Boolean is
begin
   return Year mod 4 = 0 and Year mod 100 /= 0;
end Leap
