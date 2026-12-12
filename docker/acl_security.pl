require 'docker-lib.pl';

# acl_security_form(&options)
# Render the per-user access control options for this module.
sub acl_security_form
{
my ($o) = @_;
print &ui_table_row($text{'acl_manage'},
        &ui_yesno_radio("manage", $o->{'manage'}));
print &ui_table_row($text{'acl_remove'},
        &ui_yesno_radio("remove", $o->{'remove'}));
print &ui_table_row($text{'acl_compose'},
        &ui_yesno_radio("compose", $o->{'compose'}));
}

# acl_security_save(&options)
# Save the per-user access control options for this module.
sub acl_security_save
{
my ($o) = @_;
$o->{'manage'} = $in{'manage'};
$o->{'remove'} = $in{'remove'};
$o->{'compose'} = $in{'compose'};
}

1;
