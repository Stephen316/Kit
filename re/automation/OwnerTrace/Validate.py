import re


def address(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{1,16}', value):
        raise ValueError('address_shape')
    return int(value, 16)


def integer(value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError('integer_shape')


def validate(facts, start, end):
    fields = dict(calls={'site','target'}, indirect={'site','status'},
                  member_access={'site','member_offset','width_bytes','access'},
                  archive_reads={'site','primitive','width_bytes','member_candidates'},
                  numeric_predicates={'site','operation','constant_unsigned','width_bytes','meaning'},
                  stores={'site','member_offset','width_bytes','value_kind','guard'}, xrefs={'site','call','data'})
    if set(facts) != set(fields) | {'schema','provider','target_sha256','start','end','unknowns'}:
        raise ValueError('facts_shape')
    for field, keys in fields.items():
        values = facts[field]
        if not isinstance(values, list) or len(values) > 50000:
            raise ValueError('facts_budget')
        for row in values:
            if not isinstance(row, dict) or set(row) != keys:
                raise ValueError('row_shape')
            site = address(row['site'])
            if field != 'xrefs' and not start <= site < end:
                raise ValueError('site_scope')
            if 'target' in row:
                address(row['target'])
            if 'member_offset' in row:
                integer(row['member_offset'], 0xfffff)
            if 'width_bytes' in row:
                integer(row['width_bytes'], 16)
            if field == 'archive_reads':
                if row['primitive'] not in ('unresolved_archive_operation','f64','f32','i64','u64','i32','u32','i16','u16','i8','u8','object_reference'):
                    raise ValueError('primitive_shape')
                if not isinstance(row['member_candidates'], list) or len(row['member_candidates']) > 64:
                    raise ValueError('member_candidates_shape')
                for member in row['member_candidates']:
                    integer(member, 0xfffff)
            if field == 'member_access' and row['access'] not in ('read','write'):
                raise ValueError('access_shape')
            if field == 'numeric_predicates':
                if row['operation'] not in ('INT_EQUAL','INT_NOTEQUAL','INT_LESS','INT_SLESS','INT_LESSEQUAL','INT_SLESSEQUAL'):
                    raise ValueError('predicate_shape')
                if not isinstance(row['constant_unsigned'], str) or not re.fullmatch('[0-9]{1,20}', row['constant_unsigned']):
                    raise ValueError('constant_shape')
                if row['meaning'] != 'numeric_comparison_only':
                    raise ValueError('meaning_shape')
            if field == 'stores' and (row['value_kind'] not in ('constant','derived_or_copied') or row['guard'] != 'unresolved'):
                raise ValueError('store_shape')
            if field == 'indirect' and row['status'] != 'unresolved_indirection':
                raise ValueError('indirection_shape')
            if field == 'xrefs' and (type(row['call']) is not bool or type(row['data']) is not bool):
                raise ValueError('xref_shape')
    if facts['unknowns'] != ['static_only','partial_project_analysis','version_source_unproven','fixup_guards_unproven']:
        raise ValueError('unknowns_shape')
