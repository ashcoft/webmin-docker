#!/usr/bin/perl
# images.cgi
# List, pull and prune Docker images.

require './docker-lib.pl';
&ReadParse();

my ($images, $err) = &list_images();
my $version = &docker_version();
my $verstr = $version && $version->{'Server'} ?
        $version->{'Server'}->{'Version'} : undef;

&ui_print_header(undef, $text{'images_title'}, "", undef, 1, 1, undef,
        &nav_links('images'), undef, undef,
        $verstr ? &text('index_version', &html_escape($verstr)) : undef);

print &show_message(\%in);

if (!$images) {
        print &ui_alert_box(&text('index_error',
                &html_escape($err || 'unknown')), 'danger');
        print &config_hint();
        &ui_print_footer("/", $text{'module_name'});
        exit;
        }

if (&can_write() && &acl_can('manage')) {
        print &ui_form_start("image.cgi", "post");
        print &ui_hidden("action", "pull");
        print &ui_table_start($text{'images_pull'}, undef, 2);
        print &ui_table_row($text{'images_ref'},
                &ui_textbox("ref", undef, 60));
        print &ui_table_row("", &ui_submit($text{'images_pull_btn'}));
        print &ui_table_end();
        print &ui_form_end();
        }

if (&can_write() && $config{'allow_prune'} && &acl_can('remove')) {
        print &ui_form_start("image.cgi", "post", undef,
                "onsubmit=\"return confirm('".
                &quote_javascript($text{'confirm_prune'})."')\"");
        print &ui_hidden("action", "prune");
        print &ui_table_start($text{'images_prune'}, undef, 2);
        print &ui_table_row($text{'images_prune_mode'},
                &ui_select("all", 0, [
                        [0, $text{'images_prune_dangling'}],
                        [1, $text{'images_prune_all'}] ]));
        print &ui_table_row("", &ui_submit($text{'images_prune_btn'}));
        print &ui_table_end();
        print &ui_form_end();
        }

my @heads = ($text{'th_repository'}, $text{'th_tag'}, $text{'th_id'},
             $text{'th_size'}, $text{'th_created'}, $text{'th_actions'});
print &ui_columns_start(\@heads, 100);
foreach my $img (sort { ($a->{'Repository'} cmp $b->{'Repository'}) ||
                        ($a->{'Tag'} cmp $b->{'Tag'}) } @$images) {
        my $ref = $img->{'Repository'};
        if ($ref ne '<none>' && $img->{'Tag'} && $img->{'Tag'} ne '<none>') {
                $ref .= ':'.$img->{'Tag'};
                }
        elsif ($ref eq '<none>') {
                $ref = $img->{'ID'};
                }
        my @acts;
        if (&can_write() && $config{'allow_remove'} && &acl_can('remove')) {
                push(@acts, &action_form('image.cgi',
                        [['action', 'remove'], ['ref', $ref]],
                        $text{'act_remove'}, $text{'confirm_remove_image'}));
                }
        print &ui_columns_row([
                &html_escape($img->{'Repository'}),
                &html_escape($img->{'Tag'}),
                &html_escape($img->{'ID'}),
                &html_escape($img->{'Size'}),
                &html_escape($img->{'CreatedSince'}),
                join(' ', @acts),
                ]);
        }
print &ui_columns_end();

&ui_print_footer("/", $text{'module_name'});
