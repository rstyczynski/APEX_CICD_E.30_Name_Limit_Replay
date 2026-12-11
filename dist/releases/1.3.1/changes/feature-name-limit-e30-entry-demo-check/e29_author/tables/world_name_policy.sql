-- liquibase formatted sql
-- changeset E29_AUTHOR:1796986127899 stripComments:false  logicalFilePath:feature-name-limit-e30-entry-demo-check/e29_author/tables/world_name_policy.sql
-- sqlcl_snapshot src/database/e29_author/tables/world_name_policy.sql:null:6d1b18836095418c1b1dbed41e01974d4b9ca6e3:create

create table world_name_policy (
    policy_id  number,
    name_limit number(3, 0) not null enable
);

alter table world_name_policy
    add constraint world_name_policy_pk primary key ( policy_id )
        using index enable;

alter table world_name_policy
    add constraint world_name_policy_range check ( name_limit between 1 and 100 ) enable;

alter table world_name_policy add constraint world_name_policy_singleton check ( policy_id = 1 ) enable;

