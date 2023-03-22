use crate::base_traits::DefaultId;
use crate::other::controlflowmanager::{HasControlFlowManagerImmutableState, HasControlFlowManagerMutableState};
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::PostponedInit;
use crate::other::state::{HasGetCarriedState, HasGetCarriedStateMut, ImmutableState, MutableState};

pub fn persist_until_all_satisfied<MutableState, ImmutableState, ResultValue, ChildResultValue, ParseFn, StateStepFn, CombineResultValuesFn>(
    num_combinators: usize,
    mutable_state: &mut MutableState,
    immutable_state: &ImmutableState,
    mut parse: ParseFn,
    state_step: StateStepFn,
    combine_result_values: CombineResultValuesFn,
) -> Result<ParseResult<ResultValue>, String>
where
    ImmutableState: Clone + HasGetCarriedState + HasGetCarriedStateMut + HasControlFlowManagerImmutableState,
    MutableState: HasControlFlowManagerMutableState,
    ParseFn: FnMut(DefaultId, &mut MutableState, &ImmutableState) -> Result<ParseResult<ChildResultValue>, String>,
    StateStepFn: Fn(&mut ImmutableState, &ParseResult<ChildResultValue>),
    CombineResultValuesFn: Fn(Vec<ChildResultValue>) -> ResultValue,
{
    let mut immutable_state = immutable_state.clone();
    let mut continuation_stack = vec![];
    let mut result_values = vec![];
    let mut i = 0;

    loop {
        let result = parse(i, mutable_state, &immutable_state);

        if let Ok(parse_result) = result {
            if immutable_state.get_carried_state().flow.cursor != parse_result.carried.flow.cursor {
                continuation_stack.push((
                    i,
                    immutable_state.get_carried_state().string_match_state.clone(),
                    immutable_state.get_carried_state().flow.cursor,
                    parse_result.carried.flow.cursor,
                ));
            }

            state_step(&mut immutable_state, &parse_result);
            result_values.push(parse_result.value);

            i += 1;

            if i == num_combinators {
                return Ok(ParseResult {
                    value: combine_result_values(result_values),
                    carried: parse_result.carried,
                });
            }
        } else {
            if continuation_stack.is_empty() {
                return Err(result.err().unwrap());
            }
            let (i_prev, string_match_state_prev, flow_cursor_before, flow_cursor_after) =
                continuation_stack.pop().unwrap();
            i = i_prev;
            immutable_state
                .get_control_flow_manager_immutable_state_mut()
                .forget_subsequent(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_after)
                .increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_after)
                .backtrack_to_cursor(flow_cursor_before)
            ;
            immutable_state.get_carried_state_mut().string_match_state = string_match_state_prev;
            result_values.truncate(i);
        }
    }
}

pub fn recurse_without_initial_value<MutableState, ImmutableState, ResultValue, ChildResultValue, ParseFn, StateStepFn, CombineResultValuesFn>(
    mutable_state: &mut MutableState,
    immutable_state: &ImmutableState,
    mut parse: ParseFn,
    state_step: StateStepFn,
    combine_result_values: &CombineResultValuesFn,
    greedy: bool,
) -> Result<ParseResult<ResultValue>, String>
where
    ImmutableState: HasGetCarriedState + HasGetCarriedStateMut + HasControlFlowManagerImmutableState + Clone,
    MutableState: HasControlFlowManagerMutableState,
    ParseFn: FnMut(&mut MutableState, &ImmutableState) -> Result<ParseResult<ChildResultValue>, String>,
    StateStepFn: Fn(&mut ImmutableState, &ParseResult<ChildResultValue>),
    CombineResultValuesFn: Fn(Vec<ChildResultValue>) -> ResultValue,
{
    let mut continuation_stack: Vec<(ImmutableState, usize)> = vec![];
    let mut result_values = vec![];
    let mut immutable_state = immutable_state.clone();

    loop {
        immutable_state.get_carried_state_mut().flow.alloc(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), 1);

        if immutable_state
            .get_carried_state()
            .flow
            .get(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), immutable_state.get_carried_state().flow.cursor)
            >= 2
        {
            if !continuation_stack.is_empty() {
                let (state_prev, flow_cursor_after) = continuation_stack.pop().unwrap();
                let flow_cursor_before = state_prev.get_carried_state().flow.cursor;
                let mut state_prev = state_prev;
                immutable_state
                    .get_carried_state_mut()
                    .flow
                    .backtrack_to_cursor(flow_cursor_before)
                    .backtrack(1)
                    .forget_subsequent(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_after);
                immutable_state = state_prev;
                if greedy
                    && immutable_state.get_carried_state_mut().flow.get(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_before)
                        == 0
                {
                    immutable_state
                        .get_carried_state_mut()
                        .flow
                        .increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_before);
                } else {
                    immutable_state
                        .get_carried_state_mut()
                        .flow
                        .increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_after);
                }
                result_values.pop();
            } else {
                return Err("Invalid flow".to_string());
            }
            continue;
        }

        let result = parse(mutable_state, &immutable_state);

        if let Ok(mut parse_result) = result {
            if greedy
                && parse_result.carried.string_match_state
                    == immutable_state.get_carried_state_mut().string_match_state
            {
                let cursor = immutable_state.get_carried_state_mut().flow.cursor;
                immutable_state
                    .get_carried_state_mut()
                    .flow
                    .forget_subsequent(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor)
                    .increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor)
                    .backtrack(1);

                parse_result.carried.flow.increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor);
                if parse_result.carried.flow.get(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor) >= 2 {
                    continue;
                }
            }

            if immutable_state
                .get_carried_state()
                .flow
                .get(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), immutable_state.get_carried_state().flow.cursor)
                == usize::from(greedy)
            {
                result_values.push(parse_result.value);
                return Ok(ParseResult {
                    value: combine_result_values(result_values),
                    carried: parse_result.carried,
                });
            } else {
                continuation_stack
                    .push((immutable_state.clone(), parse_result.carried.flow.cursor));
                state_step(&mut immutable_state, &parse_result);
                result_values.push(parse_result.value);
            }
            continue;
        }

        if immutable_state.get_carried_state_mut().flow.has_prescribed_future() {
            let cursor = immutable_state.get_carried_state_mut().flow.cursor;
            immutable_state
                .get_carried_state_mut()
                .flow
                .forget_subsequent(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor)
                .increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor)
                .backtrack(1);
        } else if !continuation_stack.is_empty() {
            let (state_prev, flow_cursor_after) = continuation_stack.pop().unwrap();
            let flow_cursor_before = state_prev.get_carried_state().flow.cursor;
            let mut state_prev = state_prev;
            let control_flow_manager_immutable_state = immutable_state.get_control_flow_manager_immutable_state_ref();
            state_prev.get_carried_state_mut().flow = control_flow_manager_immutable_state.clone();
            state_prev.get_carried_state_mut()
                .flow
                .backtrack_to_cursor(flow_cursor_before)
                .backtrack(1)
                .forget_subsequent(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_after);
            immutable_state = state_prev;
            if greedy
                && immutable_state.get_carried_state_mut().flow.get(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_before)
                    == 0
            {
                immutable_state
                    .get_carried_state_mut()
                    .flow
                    .increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_before);
            } else {
                immutable_state
                    .get_carried_state_mut()
                    .flow
                    .increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), flow_cursor_after);
            }
            result_values.pop();
        } else {
            return Err("Invalid flow".to_string());
        }
    }
}

pub fn recurse_with_initial_value<MutableState, ImmutableState, ResultValue, ChildResultValue, ParseFn, StateStepFn, CombineResultValuesFn>(
    mutable_state: &mut MutableState,
    immutable_state: &ImmutableState,
    parse: ParseFn,
    state_step: StateStepFn,
    combine_result_values: &CombineResultValuesFn,
    greedy: bool,
) -> Result<ParseResult<ResultValue>, String>
where
    ImmutableState: HasGetCarriedState + HasGetCarriedStateMut + HasControlFlowManagerImmutableState + Clone,
    MutableState: HasControlFlowManagerMutableState,
    ParseFn: FnMut(&mut MutableState, &ImmutableState) -> Result<ParseResult<ChildResultValue>, String>,
    StateStepFn: Fn(&mut ImmutableState, &ParseResult<ChildResultValue>),
    CombineResultValuesFn: Fn(Vec<ChildResultValue>) -> ResultValue,
{
    let mut immutable_state = immutable_state.clone();
    immutable_state.get_carried_state_mut().flow.alloc(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), 1);
    if immutable_state
        .get_carried_state()
        .flow
        .get(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), immutable_state.get_carried_state().flow.cursor)
        == usize::from(!greedy)
    {
        let result = recurse_without_initial_value(
            mutable_state,
            &immutable_state,
            parse,
            state_step,
            combine_result_values,
            greedy,
        );
        if !greedy || result.is_ok() {
            return result;
        } else {
            let cursor = immutable_state.get_carried_state_mut().flow.cursor;
            immutable_state
                .get_carried_state_mut()
                .flow
                .forget_subsequent(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor)
                .increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor);
        }
    }

    if immutable_state
        .get_carried_state()
        .flow
        .get(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), immutable_state.get_carried_state().flow.cursor)
        == usize::from(greedy)
    {
        return Ok(ParseResult {
            value: combine_result_values(vec![]),
            carried: immutable_state.get_carried_state().clone(),
        });
    }

    Err("Invalid flow".to_string())
}
