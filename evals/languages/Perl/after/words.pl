# Counts each word of a text, without case. Returns a hash reference.
use strict;
use warnings;
sub count_words {
    my ($text) = @_;
    my %seen;
    foreach my $word (split ' ', lc $text) {
        $seen{$word}++;
    }
    return \%seen;
}
1;
