-- liquibase formatted sql
-- changeset E29_AUTHOR:1796980940711 stripComments:false  logicalFilePath:feature-name-limit-e30-MG3Oy4/e29_author/package_bodies/lab_runtime.sql
-- sqlcl_snapshot src/database/e29_author/package_bodies/lab_runtime.sql:87e4bd0aa48f2c717ca41d7f85529cccb6ad7470:1b929bb05a10f76ec943f081a7741e36fd0b0104:alter

create or replace package body lab_runtime as

    procedure assert_ready is
        v_state varchar2(20);
        n       number;
    begin
    -- Serializes admitted mutations with the transition into maintenance.
        select
            state
        into v_state
        from
            lab_state
        where
            state_key = 'Application'
        for update nowait;

        if v_state <> 'ready'
        or v_state is null then
            raise_application_error(-20300, 'Application is unavailable: assembly or maintenance');
        end if;

        select
            count(*)
        into n
        from
            lab_state
        where
            state_key in ( 'Foundation', 'Hello', 'World' )
            and state = 'ready';

        if n <> 3 then
            raise_application_error(-20301, 'A required component is unavailable');
        end if;
        select
            count(*)
        into n
        from
            lab_components
        where
                installed = 1
            and component in ( 'Foundation', 'Hello', 'World' )
            and version in ( '1.1.0', '2.0.0' );

        if n <> 3 then
            raise_application_error(-20302, 'Unsupported installed component versions');
        end if;
    end;

    procedure record_greeting_with_id (
        p_greeting    out varchar2,
        p_greeting_id out number,
        p_hello_id    number default null,
        p_world_id    number default null
    ) is

        h_id         number;
        w_id         number;
        h_text       varchar2(100 char);
        w_text       varchar2(100 char);
        h_prefix     varchar2(30 char);
        w_prefix     varchar2(30 char);
        w_name_limit number;
        who          varchar2(255 char) := coalesce(apex_application.g_user,
                                           sys_context('USERENV', 'SESSION_USER'));
    begin
        assert_ready;
        if who is null
           or upper(who) in ( 'NOBODY', 'APEX_PUBLIC_USER', 'ANONYMOUS' ) then
            raise_application_error(-20303, 'An authenticated user is required');
        end if;

        execute immediate 'select e.entry_id,e.entry_text,c.prefix from hello_entries e cross join hello_config c where c.config_id=1 and e.entry_id=coalesce(:id,c.default_entry_id) and e.active=''Y'''
        into
            h_id,
            h_text,
            h_prefix
            using p_hello_id;
        execute immediate 'select e.entry_id,e.entry_text,c.prefix from world_entries e cross join world_config c where c.config_id=1 and e.entry_id=coalesce(:id,c.default_entry_id) and e.active=''Y'''
        into
            w_id,
            w_text,
            w_prefix
            using p_world_id;
        select
            coalesce(
                max(name_limit),
                80
            )
        into w_name_limit
        from
            world_name_policy
        where
            policy_id = 1;

        if length(trim(w_text)) > w_name_limit then
            raise_application_error(-20305, 'World name exceeds the configured character limit');
        end if;

        p_greeting := h_prefix
                      || trim(h_text)
                      || ' '
                      || w_prefix
                      || trim(w_text);

        insert into greeting_history (
            hello_entry_id,
            world_entry_id,
            hello_text,
            world_text,
            hello_prefix,
            world_prefix,
            greeting_text,
            actor
        ) values ( h_id,
                   w_id,
                   trim(h_text),
                   trim(w_text),
                   h_prefix,
                   w_prefix,
                   p_greeting,
                   who ) returning greeting_id into p_greeting_id;

    exception
        when no_data_found then
            raise_application_error(-20304, 'Select active Hello and World entries or configure active defaults');
    end;

    function record_greeting (
        p_hello_id number default null,
        p_world_id number default null
    ) return varchar2 is
        greeting    varchar2(261 char);
        greeting_id number;
    begin
        record_greeting_with_id(greeting, greeting_id, p_hello_id, p_world_id);
        return greeting;
    end;

end;
/

