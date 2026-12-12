#!/usr/bin/perl
# container.cgi
# Perform an action on a Docker container.

require './docker-lib.pl';
&ReadParse();

&error($text{'err_readonly'}) if (!&can_write());

my $id = $in{'id'};
my $action = $in{'action'};
&error($text{'err_invalid'})
        if (!&valid_container($id) ||
            $action !~ /^(start|stop|restart|pause|unpause|kill|remove)$/);

if ($action eq 'remove') {
        &error($text{'err_denied'})
                if (!&acl_can('remove') || !$config{'allow_remove'});
        }
else {
        &error($text{'err_denied'}) if (!&acl_can('manage'));
        }

my $err = &container_action($action, $id, $in{'force'});
&error(&html_escape($err)) if ($err);

&webmin_log($action, 'container', $id);
&redirect("index.cgi?msg=".
        &urlize(&text('msg_action_on', $action, $id))."&type=success");
