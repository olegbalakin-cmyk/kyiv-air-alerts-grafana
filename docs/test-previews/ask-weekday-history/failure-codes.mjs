// Coarse diagnostic categories only. No raw exception or model output.
const PLAN_FAILURE_CODES=new Set(['json_syntax','model_output','invalid_plan','invalid_city','invalid_ordinal','invalid_metric','invalid_range','invalid_direction','invalid_date','empty_relative_period','relative_date_mismatch','ambiguous_relative_period','weekday_period_required','other_validation_error']);
export function planFailureCode(e){
 if(e instanceof SyntaxError)return 'json_syntax';
 return PLAN_FAILURE_CODES.has(e?.message)?e.message:'other_validation_error';
}
