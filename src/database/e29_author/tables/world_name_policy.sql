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


-- sqlcl_snapshot {"hash":"7e45073668c1bc5248a6db74a691b8d8e9a44533","type":"TABLE","name":"WORLD_NAME_POLICY","schemaName":"E29_AUTHOR","sxml":"\n  <TABLE xmlns=\"http://xmlns.oracle.com/ku\" version=\"1.0\">\n   <SCHEMA>E30_ENTRY_DEMO</SCHEMA>\n   <NAME>WORLD_NAME_POLICY</NAME>\n   <RELATIONAL_TABLE>\n      <COL_LIST>\n         <COL_LIST_ITEM>\n            <NAME>POLICY_ID</NAME>\n            <DATATYPE>NUMBER</DATATYPE>\n            \n         </COL_LIST_ITEM>\n         <COL_LIST_ITEM>\n            <NAME>NAME_LIMIT</NAME>\n            <DATATYPE>NUMBER</DATATYPE>\n            <PRECISION>3</PRECISION>\n            <SCALE>0</SCALE>\n            <NOT_NULL></NOT_NULL>\n            \n         </COL_LIST_ITEM>\n      </COL_LIST>\n      <CHECK_CONSTRAINT_LIST>\n         <CHECK_CONSTRAINT_LIST_ITEM>\n            <NAME>WORLD_NAME_POLICY_RANGE</NAME>\n            <CONDITION> name_limit between 1 and 100 </CONDITION>\n         </CHECK_CONSTRAINT_LIST_ITEM>\n         <CHECK_CONSTRAINT_LIST_ITEM>\n            <NAME>WORLD_NAME_POLICY_SINGLETON</NAME>\n            <CONDITION> policy_id = 1 </CONDITION>\n         </CHECK_CONSTRAINT_LIST_ITEM>\n      </CHECK_CONSTRAINT_LIST>\n      <PRIMARY_KEY_CONSTRAINT_LIST>\n         <PRIMARY_KEY_CONSTRAINT_LIST_ITEM>\n            <NAME>WORLD_NAME_POLICY_PK</NAME>\n            <COL_LIST>\n               <COL_LIST_ITEM>\n                  <NAME>POLICY_ID</NAME>\n               </COL_LIST_ITEM>\n            </COL_LIST>\n            <USING_INDEX></USING_INDEX>\n         </PRIMARY_KEY_CONSTRAINT_LIST_ITEM>\n      </PRIMARY_KEY_CONSTRAINT_LIST>\n      <DEFAULT_COLLATION>USING_NLS_COMP</DEFAULT_COLLATION>\n      <PHYSICAL_PROPERTIES>\n         <HEAP_TABLE></HEAP_TABLE>\n      </PHYSICAL_PROPERTIES>\n      \n   </RELATIONAL_TABLE>\n</TABLE>"}