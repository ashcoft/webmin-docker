#!/usr/bin/perl
# image.cgi
# Perform an action on Docker images.

require './docker-lib.pl';
&ReadParse();

&error($text{'err_readonly'}) if (!&can_write());

my $action = $in{'action'};
if ($action eq 'pull') {
        &error($text{'err_denied'}) if (!&acl_can('manage'));
        }
elsif ($action eq 'remove') {
        &error($text{'err_denied'})
                if (!&acl_can('remove') || !$config{'allow_remove'});
        }
elsif ($action eq 'prune') {
        &error($text{'err_denied'})
                if (!&acl_can('remove') || !$config{'allow_prune'});
        }
else {
        &error($text{'err_invalid'});
        }

my $err;
if ($action eq 'pull') {
        $err = &image_action('pull', $in{'ref'});
        }
elsif ($action eq 'remove') {
        $err = &image_action('remove', $in{'ref'});
        }
else {
        $err = &image_action('prune', undef, $in{'all'});
        }
&error(&html_escape($err)) if ($err);

&webmin_log($action, 'image', $in{'ref'} || 'prune');
&redirect("images.cgi?msg=".
        &urlize(&text('msg_action', $action))."&type=success");
