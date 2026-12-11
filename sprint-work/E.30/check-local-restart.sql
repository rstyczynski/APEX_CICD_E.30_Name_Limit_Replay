declare
  matches number;
begin
  select count(*) into matches from apex_release where version_no like '24.2.%';
  if matches <> 1 then raise_application_error(-20441, 'Expected APEX 24.2'); end if;
  select count(*) into matches from dba_tablespaces where tablespace_name = 'USERS';
  if matches <> 1 then raise_application_error(-20443, 'Expected the USERS tablespace'); end if;
end;
/
