"""Check whether a manually filled template has enough declared structure to review.

Passing does not authenticate references, prove independence or run a study.
"""
from .core import require, nonempty


def list_of_ids(value, name):
    require(isinstance(value, list) and all(nonempty(x) for x in value), name + ' requires string IDs')
    require(len(set(value)) == len(value), 'duplicate IDs in ' + name)
    return set(value)


def check_study(obj):
    required = {'kind', 'hypothesis', 'prediction', 'falsifying_observation', 'competing_explanations',
                'baseline_and_changed_factors', 'held_constant_factors', 'untraceable_factors',
                'task_cluster_development_ids', 'task_cluster_confirmation_ids',
                'primary_endpoint_and_denominator', 'semantic_equivalence_check',
                'stopping_and_unknown_rules', 'resource_and_verification_costs',
                'planned_model_calls', 'executed_model_calls', 'observed_results'}
    require(isinstance(obj, dict) and set(obj) == required, 'invalid study fields')
    require(obj['kind'] == 'proposed_design_not_executed', 'study checker only accepts unexecuted designs')
    require(type(obj['planned_model_calls']) is int and obj['planned_model_calls'] >= 0, 'invalid planned call count')
    require(type(obj['executed_model_calls']) is int and obj['executed_model_calls'] == 0,
            'unexecuted study must have zero executed calls')
    require(obj['observed_results'] is None, 'unexecuted study cannot contain observed results')
    dev = list_of_ids(obj['task_cluster_development_ids'], 'development')
    confirm = list_of_ids(obj['task_cluster_confirmation_ids'], 'confirmation')
    require(not dev & confirm, 'development and confirmation clusters overlap')
    for key in ('competing_explanations', 'held_constant_factors', 'untraceable_factors'):
        list_of_ids(obj[key], key)
    text_fields = ['hypothesis', 'prediction', 'falsifying_observation', 'baseline_and_changed_factors',
                   'primary_endpoint_and_denominator', 'semantic_equivalence_check',
                   'stopping_and_unknown_rules', 'resource_and_verification_costs']
    require(all(obj[k] is None or nonempty(obj[k]) for k in text_fields), 'design text must be null or nonempty')
    missing = [k for k in text_fields if obj[k] is None]
    missing += [k for k in ('competing_explanations', 'task_cluster_confirmation_ids') if not obj[k]]
    return {'design_ready_for_review': not missing, 'missing': missing,
            'executed': False, 'scope': 'declared_structure_only_not_preregistration_or_experiment'}


def check_human(obj):
    required = {'kind', 'claim_id', 'claim_text', 'task_scope', 'source_version_and_date',
                'source_excerpt_locator', 'source_completeness', 'reviewer_exposure_to_model_judgment',
                'initial_independent_values', 'adjudication', 'finding', 'missing_evidence',
                'permitted_inference_scope'}
    require(isinstance(obj, dict) and set(obj) == required, 'invalid human verification fields')
    require(obj['kind'] in ('template_not_executed', 'synthetic_teaching', 'local_verification'), 'invalid verification kind')
    require(obj['source_completeness'] in ('complete', 'partial', 'unknown'), 'invalid source completeness')
    require(obj['reviewer_exposure_to_model_judgment'] in ('unexposed', 'exposed', 'unknown'), 'invalid exposure state')
    verdicts = {'supported', 'contradicted', 'source_unsupported', 'unresolved', 'not_applicable'}
    require(obj['finding'] in verdicts, 'invalid finding')
    list_of_ids(obj['missing_evidence'], 'missing_evidence')
    values = obj['initial_independent_values']
    require(isinstance(values, list), 'initial values must be list')
    reviewers = set()
    for value in values:
        require(isinstance(value, dict) and set(value) == {'reviewer_id', 'finding', 'evidence_ref'}, 'invalid initial judgment')
        require(nonempty(value['reviewer_id']) and value['reviewer_id'] not in reviewers, 'duplicate/empty reviewer ID')
        reviewers.add(value['reviewer_id'])
        require(value['finding'] in verdicts, 'invalid initial finding')
        require(value['evidence_ref'] is None or nonempty(value['evidence_ref']), 'invalid evidence reference')
        require(value['finding'] == 'unresolved' or nonempty(value['evidence_ref']),
                'resolved initial judgment requires evidence reference')
    adj = obj['adjudication']
    if adj is not None:
        require(isinstance(adj, dict) and set(adj) == {'finding', 'actor', 'reason', 'evidence_ref'}, 'invalid adjudication')
        require(adj['finding'] in verdicts and all(nonempty(adj[k]) for k in ('actor', 'reason', 'evidence_ref')),
                'adjudication requires provenance')
        require(bool(values) and obj['finding'] == adj['finding'], 'adjudication must retain initial values and match finding')
    text = ['claim_id', 'claim_text', 'task_scope', 'source_version_and_date',
            'source_excerpt_locator', 'permitted_inference_scope']
    require(all(obj[k] is None or nonempty(obj[k]) for k in text), 'claim/source fields must be null or nonempty')
    unresolved = obj['finding'] == 'unresolved'
    if not unresolved:
        require(all(nonempty(obj[k]) for k in text), 'resolved finding requires claim and source scope')
        require(bool(values), 'resolved finding requires retained initial judgments')
        require(all(v['finding'] == 'unresolved' or nonempty(v['evidence_ref']) for v in values),
                'resolved initial judgment requires evidence reference')
        if adj is None:
            require(all(v['finding'] == obj['finding'] for v in values),
                    'changed/disputed finding requires separate adjudication')
    if obj['finding'] in ('contradicted', 'source_unsupported'):
        require(obj['source_completeness'] == 'complete', 'closed-source contradiction requires complete source')
    if obj['kind'] == 'template_not_executed':
        require(not values and adj is None and unresolved, 'blank template cannot claim performed verification')
    return {'structure_pass': True, 'finding': obj['finding'],
            'independence': 'declared_unexposed_not_certified' if obj['reviewer_exposure_to_model_judgment'] == 'unexposed' else 'not_established',
            'factual_accuracy': None, 'scope': 'record_completeness_not_evidence_authentication'}


def audit_batch(obj):
    from .core import audit_record
    require(isinstance(obj, list), 'audit batch requires an array')
    seen, reports = set(), []
    for row in obj:
        result = audit_record(row)
        require(row['record_id'] not in seen, 'duplicate audit record ID')
        seen.add(row['record_id'])
        reports.append({'record_id': row['record_id'], **result})
    return {'records': reports, 'total': len(reports),
            'records_with_findings': sum(not r['local_links_pass'] for r in reports),
            'local_links_pass': all(r['local_links_pass'] for r in reports), 'accuracy': None}
