#!/usr/bin/perl
# system.cgi
# Docker version, disk usage and prune actions.

require './docker-lib.pl';
&ReadParse();

my $version = &docker_version();
my ($df, $dferr) = &system_df();
my $verstr = $version && $version->{'Server'} ?
        $version->{'Server'}->{'Version'} : undef;

&ui_print_header(undef, $text{'system_title'}, "", undef, 1, 1, undef,
        &nav_links('system'), undef, undef,
        $verstr ? &text('index_version', &html_escape($verstr)) : undef);

print &show_message(\%in);

if (!$version) {
        print &ui_alert_box(&text('index_error',
                &html_escape($docker_error || 'unknown')), 'danger');
        print &config_hint();
        &ui_print_footer("/", $text{'module_name'});
        exit;
        }

my $client = $version->{'Client'} || {};
my $server = $version->{'Server'} || {};
print &ui_columns_start([$text{'system_client'},
                         $text{'system_server'}], 100);
print &ui_columns_row([
        &html_escape(($client->{'Version'} || '?')." (API ".
                ($client->{'ApiVersion'} || '?').")"),
        &html_escape(($server->{'Version'} || '?')." (API ".
                ($server->{'ApiVersion'} || '?').")"),
        ]);
print &ui_columns_end();

if ($df) {
        my @heads = ($text{'th_type'}, $text{'th_total'},
                     $text{'th_active'}, $text{'th_size'},
                     $text{'th_reclaimable'});
        print &ui_columns_start(\@heads, 100);
        foreach my $row (@$df) {
                print &ui_columns_row([
                        &html_escape($row->{'Type'}),
                        &html_escape($row->{'TotalCount'}),
                        &html_escape($row->{'Active'}),
                        &html_escape($row->{'Size'}),
                        &html_escape($row->{'Reclaimable'}),
                        ]);
                }
        print &ui_columns_end();
        }
else {
        print &ui_alert_box(&text('index_error',
                &html_escape($dferr || 'unknown')), 'warn');
        }

if (&can_write() && $config{'allow_prune'} && &acl_can('remove')) {
        my @actions = (
                ['prune-images', $text{'system_prune_images'}],
                ['prune-images-all', $text{'system_prune_images_all'}],
                ['prune-containers', $text{'system_prune_containers'}],
                ['prune-builder', $text{'system_prune_builder'}],
                ['prune-system', $text{'system_prune_system'}],
                );
        print "<h3>".$text{'system_prune'}."</h3>\n";
        print "<div>\n";
        foreach my $a (@actions) {
                print "<div style='margin:6px 0'>".
                        &action_form('system_action.cgi',
                                [['action', $a->[0]]], $a->[1],
                                $text{'confirm_prune'}).
                        "</div>\n";
                }
        print "</div>\n";
        }

&ui_print_footer("/", $text{'module_name'});
