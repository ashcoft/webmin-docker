#!/usr/bin/perl
# index.cgi
# Docker container overview.

require './docker-lib.pl';
&ReadParse();

my $all = defined($in{'all'}) ? $in{'all'} : $config{'show_all'};
my ($containers, $err) = &list_containers($all);
my $version = &docker_version();
my $verstr = $version && $version->{'Server'} ?
        $version->{'Server'}->{'Version'} : undef;

&ui_print_header(undef, $text{'index_title'}, "", undef, 1, 1, undef,
        &nav_links('containers'), undef, undef,
        $verstr ? &text('index_version', &html_escape($verstr)) : undef);

print &show_message(\%in);

if (!$containers) {
        print &ui_alert_box(&text('index_error',
                &html_escape($err || 'unknown')), 'danger');
        print &config_hint();
        &ui_print_footer("/", $text{'module_name'});
        exit;
        }

my @running = grep { $_->{'State'} eq 'running' } @$containers;
my @paused = grep { $_->{'State'} eq 'paused' } @$containers;
my ($images) = &list_images();
my ($df) = &system_df();
my $imgcount = $images ? scalar(@$images) : 0;
my $disktotal = 0;
foreach my $row (@{$df || []}) {
        $disktotal += &parse_size($row->{'Size'});
        }

print &ui_columns_start([
        $text{'summary_containers'}, $text{'summary_running'},
        $text{'summary_paused'}, $text{'summary_images'},
        $text{'summary_disk'} ], 100);
print &ui_columns_row([
        scalar(@$containers), scalar(@running), scalar(@paused),
        $imgcount, &html_escape(&format_size($disktotal)) ]);
print &ui_columns_end();

my @filter;
push(@filter, $all ? "<b>".$text{'filter_all'}."</b>"
                   : "<a href='index.cgi?all=1'>".$text{'filter_all'}."</a>");
push(@filter, $all ? "<a href='index.cgi?all=0'>".$text{'filter_running'}."</a>"
                   : "<b>".$text{'filter_running'}."</b>");
push(@filter, "<a href='index.cgi?all=".($all ? 1 : 0)."'>".
              $text{'filter_refresh'}."</a>");
print &ui_links_row(\@filter);

my @heads = ($text{'th_name'}, $text{'th_image'}, $text{'th_state'},
             $text{'th_status'}, $text{'th_ports'}, $text{'th_actions'});
print &ui_columns_start(\@heads, 100);
foreach my $c (sort { lc($a->{'Names'}) cmp lc($b->{'Names'}) } @$containers) {
        my $name = $c->{'Names'};
        print &ui_columns_row([
                "<a href='logs.cgi?id=".&urlize($name)."'>".
                        &html_escape($name)."</a>",
                &html_escape($c->{'Image'}),
                &state_badge($c->{'State'}, $c->{'HealthStatus'}),
                &html_escape($c->{'Status'}),
                &html_escape($c->{'Ports'} || '-'),
                &container_actions($c),
                ]);
        }
print &ui_columns_end();

&ui_print_footer("/", $text{'module_name'});
