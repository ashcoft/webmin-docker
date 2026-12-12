#!/usr/bin/perl
# docker-lib.pl
# Shared functions for the Webmin Docker module.

BEGIN { push(@INC, ".."); };
use WebminCore;
use IPC::Open3;
use IO::Select;
use Symbol 'gensym';
use JSON::PP;

&init_config();

$config{'docker_bin'} ||= &has_command('docker') || '/usr/bin/docker';
$config{'log_lines'} = 200 if (!$config{'log_lines'});
$config{'show_all'} = 1 if (!defined($config{'show_all'}));
$config{'allow_prune'} = 1 if (!defined($config{'allow_prune'}));
$config{'allow_remove'} = 1 if (!defined($config{'allow_remove'}));
$config{'redact_secrets'} = 1 if (!defined($config{'redact_secrets'}));
$config{'docker_tls_verify'} = 0 if (!defined($config{'docker_tls_verify'}));

our $docker_error;

# run_cmd(command, ...)
# Run a command without a shell and capture stdout and stderr concurrently.
sub run_cmd
{
my @cmd = @_;
my ($in, $out, $errh);
$errh = gensym;
local %ENV = %ENV;
$ENV{'DOCKER_TLS_VERIFY'} = '1' if ($config{'docker_tls_verify'});
$ENV{'DOCKER_CERT_PATH'} = $config{'docker_cert_path'}
        if ($config{'docker_cert_path'});
my $pid = eval { open3($in, $out, $errh, @cmd) };
if (!$pid) {
        $docker_error = $@ || "Failed to run $cmd[0]";
        return (127, '', $docker_error);
        }
close($in);
my $sel = IO::Select->new($out, $errh);
my ($stdout, $stderr) = ('', '');
while ($sel->count) {
        my @ready = $sel->can_read;
        foreach my $fh (@ready) {
                my $buf;
                my $n = sysread($fh, $buf, 65536);
                if (!defined($n) || $n == 0) {
                        $sel->remove($fh);
                        next;
                        }
                if (fileno($fh) == fileno($out)) {
                        $stdout .= $buf;
                        }
                else {
                        $stderr .= $buf;
                        }
                }
        }
close($out);
close($errh);
waitpid($pid, 0);
my $rc = $? >> 8;
$docker_error = $stderr if ($rc != 0 && $stderr =~ /\S/);
return ($rc, $stdout, $stderr);
}

# docker_cmd(docker-arguments...)
# Run the configured docker binary, adding a remote host when configured.
sub docker_cmd
{
my @args = @_;
my @cmd = ($config{'docker_bin'});
push(@cmd, '-H', $config{'docker_host'}) if ($config{'docker_host'});
push(@cmd, @args);
return &run_cmd(@cmd);
}

# compose_cmd(arguments...)
# Run docker compose, or a legacy docker-compose binary when configured.
sub compose_cmd
{
my @args = @_;
return &run_cmd($config{'compose_bin'}, @args) if ($config{'compose_bin'});
return &docker_cmd('compose', @args);
}

sub trim
{
my ($s) = @_;
$s = '' if (!defined($s));
$s =~ s/^\s+//;
$s =~ s/\s+$//;
return $s;
}

sub docker_available
{
return 0 if (!$config{'docker_bin'} || !-x $config{'docker_bin'});
my ($rc) = &docker_cmd('version', '--format', '{{.Server.Version}}');
return $rc == 0 ? 1 : 0;
}

sub docker_version
{
my ($rc, $out) = &docker_cmd('version', '--format', '{{json .}}');
return undef if ($rc != 0);
my $v = eval { JSON::PP->new->decode($out) };
return ref($v) eq 'HASH' ? $v : undef;
}

sub parse_json_lines
{
my ($out) = @_;
my @rows;
foreach my $line (split(/\r?\n/, $out)) {
        next if ($line !~ /\S/);
        my $row = eval { JSON::PP->new->decode($line) };
        return (undef, "Invalid JSON from Docker: $line") if (ref($row) ne 'HASH');
        push(@rows, $row);
        }
return (\@rows, undef);
}

sub docker_json_lines
{
my @args = @_;
my ($rc, $out, $err) = &docker_cmd(@args);
return (undef, &trim($err || $out) || 'command failed') if ($rc != 0);
return &parse_json_lines($out);
}

sub list_containers
{
my ($all) = @_;
my @args = ('ps', '--format', '{{json .}}');
push(@args, '--all') if ($all);
return &docker_json_lines(@args);
}

sub list_images
{
return &docker_json_lines('images', '--format', '{{json .}}');
}

sub system_df
{
return &docker_json_lines('system', 'df', '--format', '{{json .}}');
}

sub list_compose
{
my ($rc, $out, $err) = &compose_cmd('ls', '--all', '--format', 'json');
return (undef, &trim($err || $out) || 'docker compose is not available')
        if ($rc != 0);
my $rows = eval { JSON::PP->new->decode($out) };
return (undef, 'Invalid JSON from docker compose')
        if (ref($rows) ne 'ARRAY');
return ($rows, undef);
}

# Strict validation. Every value that reaches the command line passes here.
sub valid_container
{
my ($id) = @_;
return 0 if (!defined($id) || $id eq '' || length($id) > 128);
return $id =~ /^[A-Za-z0-9][A-Za-z0-9_.-]*$/ ? 1 : 0;
}

sub valid_image
{
my ($ref) = @_;
return 0 if (!defined($ref) || $ref eq '' || length($ref) > 255);
return $ref =~ /^[A-Za-z0-9][A-Za-z0-9_.\/:@-]*$/ ? 1 : 0;
}

sub valid_project
{
my ($p) = @_;
return 0 if (!defined($p) || $p eq '' || length($p) > 128);
return $p =~ /^[A-Za-z0-9][A-Za-z0-9_.-]*$/ ? 1 : 0;
}

sub container_action
{
my ($action, $id, $force) = @_;
return $text{'err_invalid'} if (!&valid_container($id));
my %map = (start => 'start', stop => 'stop', restart => 'restart',
           pause => 'pause', unpause => 'unpause', kill => 'kill',
           remove => 'rm');
my $verb = $map{$action};
return $text{'err_invalid'} if (!$verb);
my @args = ($verb);
push(@args, '-f') if ($action eq 'remove' && $force);
push(@args, $id);
my ($rc, $out, $err) = &docker_cmd(@args);
return undef if ($rc == 0);
return &trim($err || $out) || &text('err_action', $action);
}

sub image_action
{
my ($action, $ref, $all) = @_;
if ($action eq 'pull' || $action eq 'remove') {
        return $text{'err_invalid'} if (!&valid_image($ref));
        my $verb = $action eq 'pull' ? 'pull' : 'rmi';
        my ($rc, $out, $err) = &docker_cmd($verb, $ref);
        return undef if ($rc == 0);
        return &trim($err || $out) || &text('err_action', $action);
        }
if ($action eq 'prune') {
        my @args = ('image', 'prune', '-f');
        push(@args, '-a') if ($all);
        my ($rc, $out, $err) = &docker_cmd(@args);
        return undef if ($rc == 0);
        return &trim($err || $out) || &text('err_action', 'prune');
        }
return $text{'err_invalid'};
}

sub system_action
{
my ($action) = @_;
my %cmds = (
        'prune-images'     => ['image', 'prune', '-f'],
        'prune-images-all' => ['image', 'prune', '-a', '-f'],
        'prune-containers' => ['container', 'prune', '-f'],
        'prune-builder'    => ['builder', 'prune', '-f'],
        'prune-system'     => ['system', 'prune', '-f'],
        );
my $cmd = $cmds{$action};
return $text{'err_invalid'} if (!$cmd);
my ($rc, $out, $err) = &docker_cmd(@$cmd);
return undef if ($rc == 0);
return &trim($err || $out) || &text('err_action', $action);
}

sub compose_action
{
my ($project, $action) = @_;
return $text{'err_invalid'} if (!&valid_project($project));
my %allowed = (up => 1, down => 1, restart => 1, stop => 1,
               start => 1, pull => 1);
return $text{'err_invalid'} if (!$allowed{$action});
my ($projects, $err) = &list_compose();
return $err if (!$projects);
my ($p) = grep { $_->{'Name'} eq $project } @$projects;
return $text{'err_invalid'} if (!$p);
my @files = grep { /\S/ } split(/\s*,\s*/, $p->{'ConfigFiles'} || '');
return &text('err_action', 'compose') if (!@files);
my @args;
foreach my $f (@files) {
        return $text{'err_invalid'} if ($f !~ m#^/# || !-f $f);
        push(@args, '-f', $f);
        }
push(@args, '-p', $project, $action);
push(@args, '-d') if ($action eq 'up');
my ($rc, $out, $errout) = &compose_cmd(@args);
return undef if ($rc == 0);
return &trim($errout || $out) || &text('err_action', "compose $action");
}

sub acl_can
{
my ($what) = @_;
my $acl = &get_module_acl();
return 1 if (!$acl || !%$acl);
return $acl->{$what} ? 1 : 0;
}

sub can_write
{
return &is_readonly_mode() ? 0 : 1;
}

sub nav_links
{
my ($active) = @_;
my @pages = (
        ['containers', 'index.cgi'],
        ['images', 'images.cgi'],
        ['compose', 'compose.cgi'],
        ['system', 'system.cgi'],
        );
my @links;
foreach my $p (@pages) {
        my ($key, $url) = @$p;
        my $label = $text{"nav_$key"};
        push(@links, $key eq $active ? "<b>$label</b>"
                                    : "<a href='$url'>$label</a>");
        }
return &ui_links_row(\@links);
}

sub state_badge
{
my ($state, $health) = @_;
my %color = (running => '#15803d', exited => '#b91c1c',
             paused => '#b45309', created => '#0369a1',
             restarting => '#b45309', dead => '#b91c1c',
             removing => '#b45309');
my $c = $color{$state} || '#4b5563';
my $label = ucfirst($state || 'unknown');
$label .= " ($health)" if ($health && $health ne 'none');
return "<span style='color:$c;font-weight:bold'>&#9679;</span> ".
       &html_escape($label);
}

sub action_form
{
my ($script, $fields, $label, $confirm) = @_;
my $html = "<form method='post' action='$script' style='display:inline'>";
foreach my $f (@$fields) {
        $html .= &ui_hidden($f->[0], $f->[1]);
        }
my $js = '';
if ($confirm) {
        $js = " onclick=\"return confirm('".&quote_javascript($confirm)."')\"";
        }
$html .= "<input type='submit' class='ui_button' value='".
         &html_escape($label)."'$js>";
$html .= "</form>";
return $html;
}

sub container_actions
{
my ($c) = @_;
my $name = $c->{'Name'};
my @out;
if (&can_write() && &acl_can('manage')) {
        if ($c->{'State'} eq 'running') {
                push(@out, &action_form('container.cgi',
                        [['id', $name], ['action', 'stop']], $text{'act_stop'}));
                push(@out, &action_form('container.cgi',
                        [['id', $name], ['action', 'restart']], $text{'act_restart'}));
                push(@out, &action_form('container.cgi',
                        [['id', $name], ['action', 'pause']], $text{'act_pause'}));
                }
        elsif ($c->{'State'} eq 'paused') {
                push(@out, &action_form('container.cgi',
                        [['id', $name], ['action', 'unpause']], $text{'act_unpause'}));
                push(@out, &action_form('container.cgi',
                        [['id', $name], ['action', 'stop']], $text{'act_stop'}));
                }
        else {
                push(@out, &action_form('container.cgi',
                        [['id', $name], ['action', 'start']], $text{'act_start'}));
                }
        }
push(@out, "<a href='logs.cgi?id=".&urlize($name)."'>".$text{'act_logs'}."</a>");
push(@out, "<a href='inspect.cgi?id=".&urlize($name)."'>".$text{'act_inspect'}."</a>");
if (&can_write() && $config{'allow_remove'} && &acl_can('remove')) {
        push(@out, &action_form('container.cgi',
                [['id', $name], ['action', 'remove']], $text{'act_remove'},
                $text{'confirm_remove'}));
        }
return join(' ', @out);
}

sub parse_size
{
my ($s) = @_;
return 0 if (!defined($s));
return 0 if ($s !~ /([0-9.]+)\s*([KMGTP]?B)/i);
my ($n, $u) = ($1, uc($2));
my %mult = (B => 1, KB => 1024, MB => 1024**2, GB => 1024**3,
            TB => 1024**4, PB => 1024**5);
return $n * ($mult{$u} || 1);
}

sub format_size
{
my ($b) = @_;
return '-' if (!$b);
my @u = ('B', 'KB', 'MB', 'GB', 'TB', 'PB');
my $i = 0;
while ($b >= 1024 && $i < $#u) {
        $b /= 1024;
        $i++;
        }
return sprintf($i ? '%.2f %s' : '%d %s', $b, $u[$i]);
}

sub config_hint
{
return "<p>".&text('index_config_hint')."</p>".
       &ui_config_link($text{'config_link'});
}

sub show_message
{
my ($in) = @_;
return '' if (!$in->{'msg'});
my $type = $in->{'type'} =~ /^(success|info|warn|danger)$/ ?
        $in->{'type'} : 'info';
return &ui_alert_box(&html_escape($in->{'msg'}), $type);
}

1;
