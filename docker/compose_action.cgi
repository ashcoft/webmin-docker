#!/usr/bin/perl
# compose_action.cgi
# Run a lifecycle action against a known Compose project.

require './docker-lib.pl';
&ReadParse();

&error($text{'err_readonly'}) if (!&can_write());
&error($text{'err_denied'}) if (!&acl_can('compose'));

my $project = $in{'project'};
my $action = $in{'action'};
&error($text{'err_invalid'})
        if (!&valid_project($project) ||
            $action !~ /^(up|down|restart|stop|start|pull)$/);

my $err = &compose_action($project, $action);
&error(&html_escape($err)) if ($err);

&webmin_log($action, 'compose', $project);
&redirect("compose.cgi?msg=".
        &urlize(&text('msg_action_on', $action, $project))."&type=success");
