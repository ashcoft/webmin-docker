#!/usr/bin/perl
# logs.cgi
# Show the logs of a Docker container.

require './docker-lib.pl';
&ReadParse();

my $id = $in{'id'};
&error($text{'err_invalid'}) if (!&valid_container($id));

my $lines = int($in{'lines'} || $config{'log_lines'});
$lines = 10 if ($lines < 10);
$lines = 5000 if ($lines > 5000);
my $auto = $in{'auto'} ? 1 : 0;

my ($rc, $out, $err) = &docker_cmd('logs', '--tail', $lines,
        '--timestamps', $id);
my $log = $out.$err;
$log = $text{'logs_empty'} if (!$log);

&ui_print_header(undef, &text('logs_title', &html_escape($id)),
        "", undef, 1, 1, undef, &nav_links('containers'), undef, undef);

print "<p><a href='index.cgi'>&larr; ".$text{'logs_back'}."</a></p>\n";

print &ui_form_start("logs.cgi", "get");
print &ui_hidden("id", $id);
print &ui_table_start(undef, undef, 4);
print &ui_table_row($text{'logs_lines'},
        &ui_textbox("lines", $lines, 6));
print &ui_table_row($text{'logs_auto'},
        "<input type='checkbox' name='auto' value='1'".
        ($auto ? " checked" : "").">");
print &ui_table_row("", &ui_submit($text{'logs_refresh'}));
print &ui_table_end();
print &ui_form_end();

print "<pre style='max-height:70vh;overflow:auto;white-space:pre-wrap;".
      "padding:10px;border:1px solid #8884;border-radius:4px'>".
      &html_escape($log)."</pre>\n";

if ($auto) {
        my $url = "logs.cgi?id=".&urlize($id)."&lines=$lines&auto=1";
        print "<script>setTimeout(function(){location.href='".
              &quote_javascript($url)."';},5000);</script>\n";
        }

&ui_print_footer("/", $text{'module_name'});
