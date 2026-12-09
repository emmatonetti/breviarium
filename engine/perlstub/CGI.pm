# Minimal stand-in for the CGI module, enough to run Divinum Officium from
# the command line. Parameters are read from the QUERY_STRING environment
# variable, exactly as a web server would pass them.
package CGI;
use strict;
use warnings;
our %P;

sub new {
  my $class = shift;
  %P = ();
  my $qs = $ENV{QUERY_STRING} // '';
  for my $pair (split /&/, $qs) {
    my ($k, $v) = split /=/, $pair, 2;
    next unless defined $k;
    $v //= '';
    for ($k, $v) { s/\+/ /g; s/%([0-9A-Fa-f]{2})/chr(hex $1)/ge; }
    $P{$k} = $v;
  }
  return bless {}, $class;
}
sub param  { my ($s, $k) = @_; return keys %P unless defined $k; return $P{$k}; }
sub cookie { return undef }
sub header { return '' }
sub url    { return '' }
sub delete { delete $P{ $_[1] } }
1;
