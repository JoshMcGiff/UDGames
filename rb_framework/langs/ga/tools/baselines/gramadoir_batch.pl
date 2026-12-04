# An Gramadoir (Lingua::GA::Gramadoir, Kevin Scannell) on one sentence per line of stdin (UTF-8), one process for all of them.
# Output (UTF-8):  VERSION<TAB>v,  then per input line  SENT<TAB>n  followed by one  ERR<TAB><error .../>  per error,  then END.
# Called by gramadoir_baseline.py.  Install:  cpanm Lingua::GA::Gramadoir
use strict;
use warnings;
use Lingua::GA::Gramadoir;

binmode STDIN, ':raw';                       # bytes: the module converts them from input_encoding itself
binmode STDOUT, ':encoding(UTF-8)';          # it returns perl character strings
$| = 1;
my $g = Lingua::GA::Gramadoir->new(input_encoding => 'utf-8', interface_language => 'en', fix_spelling => 0, use_ignore_file => 0);
print "VERSION\t$Lingua::GA::Gramadoir::VERSION\n";
my $n = 0;
while (my $line = <STDIN>) {
	$line =~ s/\r?\n\z//;
	print "SENT\t", $n++, "\n";
	my $errors = $g->grammatical_errors($line) || [];
	for my $e (@$errors) { $e =~ s/[\r\n]+/ /g; print "ERR\t$e\n"; }
}
print "END\n";
