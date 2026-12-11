whenever sqlerror exit failure rollback
whenever oserror exit failure rollback
set echo off verify off serveroutput on
alter session set container=FREEPDB1;
set serveroutput on
declare
  target_schema varchar2(30) := '&1';
  target_app number := &2;
  n number;
begin
  if not ((target_schema='E29_TARGET2' and target_app=829002)
       or (target_schema='E29_QUALIFIED' and target_app=829003)
       or (target_schema='E29_VISUAL' and target_app=829004)
       or (target_schema='E30_AUTHOR_REPLAY' and target_app=830003)
       or (target_schema='E30_PATCH' and target_app=830001)
       or (target_schema='E30_MIGRATION' and target_app=830002)
       or (target_schema='E30_LEARNER' and target_app=830016)
       or (target_schema='E30_RUN_' || to_char(target_app) and target_app between 830100 and 830199)) then
    raise_application_error(-20420,'Target is not an allowed tutorial app/schema pair');
  end if;
  select count(*) into n from apex_applications
   where (application_id=target_app and (owner<>target_schema or workspace<>'E1_DEV_C'))
      or (owner=target_schema and application_id<>target_app);
  if n<>0 then raise_application_error(-20421,'Unexpected application ownership; cleanup refused'); end if;
  select count(*) into n from apex_workspace_schemas
   where schema=target_schema and workspace_name<>'E1_DEV_C';
  if n<>0 then raise_application_error(-20422,'Schema belongs to another workspace'); end if;
  select count(*) into n from apex_applications where application_id=target_app;
  if n=1 then apex_instance_admin.remove_application(p_application_id=>target_app); end if;
  select count(*) into n from apex_workspace_schemas
   where schema=target_schema and workspace_name='E1_DEV_C';
  if n>0 then apex_instance_admin.remove_schema(p_workspace=>'E1_DEV_C',p_schema=>target_schema); end if;
  select count(*) into n from dba_users where username=target_schema;
  if n=1 then execute immediate 'drop user '||dbms_assert.simple_sql_name(target_schema)||' cascade'; end if;
  select count(*) into n from dba_users where username=target_schema;
  if n<>0 then raise_application_error(-20423,'Schema remains after cleanup'); end if;
  select count(*) into n from apex_applications where application_id=target_app;
  if n<>0 then raise_application_error(-20424,'Application remains after cleanup'); end if;
  dbms_output.put_line('TUTORIAL_TARGET_REMOVED '||target_schema||' '||target_app);
end;
/
exit success
