create or replace editionable trigger world_entries_guard before
    insert or update on world_entries
    for each row
declare
    n          number;
    name_limit number;
begin
    lab_runtime.assert_ready;
    :new.entry_text := trim(:new.entry_text);
    if inserting
    or :new.entry_text <> :old.entry_text then
        select
            coalesce(
                max(p.name_limit),
                80
            )
        into name_limit
        from
            world_name_policy p
        where
            p.policy_id = 1;

        if length(:new.entry_text) > name_limit then
            raise_application_error(-20305, 'World name exceeds the configured character limit');
        end if;

    end if;

    if :new.active = 'N' then
        select
            count(*)
        into n
        from
            world_config
        where
            default_entry_id = :new.entry_id;

        if n > 0 then
            raise_application_error(-20320, 'Choose another active World default before deactivation');
        end if;
    end if;

end;
/

alter trigger world_entries_guard enable;


-- sqlcl_snapshot {"hash":"9e6ff68a1fe13e1e7f070f5b1152fcef551ca909","type":"TRIGGER","name":"WORLD_ENTRIES_GUARD","schemaName":"E29_AUTHOR","sxml":""}