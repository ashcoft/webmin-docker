#!/usr/bin/perl
# compose.cgi
# List Docker Compose projects and offer lifecycle actions.

require './docker-lib.pl';
&ReadParse();

my ($projects, $err) = &list_compose();
my $version = &docker_version();
my $verstr = $version && $version->{'Server'} ?
        $version->{'Server'}->{'Version'} : undef;

&ui_print_header(undef, $text{'compose_title'}, "", undef, 1, 1, undef,
        &nav_links('compose'), undef, undef,
        $verstr ? &text('index_version', &html_escape($verstr)) : undef);

print &show_message(\%in);

if (!$projects) {
        print &ui_alert_box($text{'compose_unavailable'}.
                ($err ? " (".&html_escape($err).")" : ""), 'warn');
        &ui_print_footer("/", $text{'module_name'});
        exit;
        }

if (!@$projects) {
        print &ui_alert_box($text{'compose_none'}, 'info');
        &ui_print_footer("/", $text{'module_name'});
        exit;
        }

my @heads = ($text{'th_project'}, $text{'th_status'},
             $text{'th_config'}, $text{'th_actions'});
print &ui_columns_start(\@heads, 100);
foreach my $p (sort { lc($a->{'Name'}) cmp lc($b->{'Name'}) } @$projects) {
        my @acts;
        if (&can_write() && &acl_can('compose')) {
                push(@acts, &action_form('compose_action.cgi',
                        [['project', $p->{'Name'}], ['action', 'up']],
                        $text{'act_up'}));
                push(@acts, &action_form('compose_action.cgi',
                        [['project', $p->{'Name'}], ['action', 'restart']],
                        $text{'act_restart'}));
                push(@acts, &action_form('compose_action.cgi',
                        [['project', $p->{'Name'}], ['action', 'stop']],
                        $text{'act_stop'}));
                push(@acts, &action_form('compose_action.cgi',
                        [['project', $p->{'Name'}], ['action', 'pull']],
                        $text{'act_pull'}));
                push(@acts, &action_form('compose_action.cgi',
                        [['project', $p->{'Name'}], ['action', 'down']],
                        $text{'act_down'}, $text{'confirm_down'}));
                }
        print &ui_columns_row([
                &html_escape($p->{'Name'}),
                &html_escape($p->{'Status'}),
                &html_escape($p->{'ConfigFiles'}),
                join(' ', @acts),
                ]);
        }
print &ui_columns_end();

&ui_print_footer("/", $text{'module_name'});
