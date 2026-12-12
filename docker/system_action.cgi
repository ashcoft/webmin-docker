#!/usr/bin/perl
# system_action.cgi
# Run a Docker system prune action.

require './docker-lib.pl';
&ReadParse();

&error($text{'err_readonly'}) if (!&can_write());
&error($text{'err_denied'})
        if (!&acl_can('remove') || !$config{'allow_prune'});

my $action = $in{'action'};
&error($text{'err_invalid'})
        if ($action !~ /^(prune-images|prune-images-all|prune-containers|prune-builder|prune-system)$/);

my $err = &system_action($action);
&error(&html_escape($err)) if ($err);

&webmin_log($action, 'system', 'docker');
&redirect("system.cgi?msg=".
        &urlize(&text('msg_action', $action))."&type=success");
