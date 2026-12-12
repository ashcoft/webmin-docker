#!/usr/bin/perl
# inspect.cgi
# Show docker inspect output for a container.

require './docker-lib.pl';
&ReadParse();

my $id = $in{'id'};
&error($text{'err_invalid'}) if (!&valid_container($id));

my ($rc, $out, $err) = &docker_cmd('inspect', $id);
my $pretty = $out;
my $j = eval { JSON::PP->new->decode($out) };
if ($config{'redact_secrets'} && ref($j) eq 'ARRAY') {
        foreach my $ct (@$j) {
                my $env = $ct->{'Config'} && $ct->{'Config'}->{'Env'};
                next if (ref($env) ne 'ARRAY');
                foreach my $e (@$env) {
                        if ($e =~ /^[^=]*(PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY|PRIVATE_KEY|ACCESS_KEY|CREDENTIAL)[^=]*=/i) {
                                $e =~ s/=.*$/=********/;
                                }
                        }
                }
        }
$pretty = JSON::PP->new->pretty->canonical->encode($j)
        if (ref($j) eq 'ARRAY' || ref($j) eq 'HASH');
$pretty = $err if ($rc != 0 && $err =~ /\S/);

&ui_print_header(undef, &text('inspect_title', &html_escape($id)),
        "", undef, 1, 1, undef, &nav_links('containers'), undef, undef);

print "<p><a href='index.cgi'>&larr; ".$text{'logs_back'}."</a></p>\n";
print "<p>".$text{'inspect_redacted'}."</p>\n" if ($config{'redact_secrets'});
print "<pre style='max-height:75vh;overflow:auto;white-space:pre-wrap;".
      "padding:10px;border:1px solid #8884;border-radius:4px'>".
      &html_escape($pretty)."</pre>\n";

&ui_print_footer("/", $text{'module_name'});
