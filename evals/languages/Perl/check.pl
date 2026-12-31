use strict;
use warnings;
require './words.pl';
my $words = count_words('The cat  the dog');
die 'wrong' unless join(',', map { "$_=$words->{$_}" } sort keys %$words) eq 'cat=1,dog=1,the=2';
print "RIGHT\n";
