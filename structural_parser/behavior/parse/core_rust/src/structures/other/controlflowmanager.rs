use pyo3::prelude::*;
use std::cmp::min;

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ControlFlowManagerMutableState {
    pub(crate) history: Vec<usize>,
}

impl ControlFlowManagerMutableState {
    pub(crate) fn new() -> Self {
        ControlFlowManagerMutableState { history: Vec::new() }
    }
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ControlFlowManagerImmutableState {
    pub(crate) cursor: usize,
    head: usize,
}

impl ControlFlowManagerImmutableState {
    pub(crate) fn new() -> Self {
        ControlFlowManagerImmutableState { cursor: 0, head: 0 }
    }

    pub(crate) fn alloc(
        &mut self,
        mutable_state: &mut ControlFlowManagerMutableState,
        _p0: usize,
    ) -> &mut Self {
        if self.cursor == self.head {
            mutable_state.history.push(0);
            self.head += 1;
        }
        self.cursor += 1;
        debug_assert!(self.cursor <= self.head);
        debug_assert!(self.head <= mutable_state.history.len());
        self
    }

    pub(crate) fn get(
        &self,
        mutable_state: &mut ControlFlowManagerMutableState,
        p0: usize,
    ) -> usize {
        debug_assert!(p0 >= self.cursor);
        mutable_state.history[p0 - 1]
    }

    fn set(
        &mut self,
        mutable_state: &mut ControlFlowManagerMutableState,
        p0: usize,
        p1: usize,
    ) -> &mut ControlFlowManagerImmutableState {
        debug_assert!(p1 >= self.cursor);
        mutable_state.history[p1 - 1] = p0;
        self
    }

    pub(crate) fn increment(
        &mut self,
        mutable_state: &mut ControlFlowManagerMutableState,
        p0: usize,
    ) -> &mut ControlFlowManagerImmutableState {
        debug_assert!(p0 >= self.cursor);
        let cursor = self.get(mutable_state, p0);
        self.set(mutable_state, cursor + 1, p0)
    }

    pub(crate) fn backtrack(&mut self, p0: usize) -> &mut ControlFlowManagerImmutableState {
        self.cursor -= p0;
        self
    }

    pub(crate) fn backtracking(&self) -> bool {
        self.cursor != self.head
    }
    pub(crate) fn backtrack_to_cursor(&mut self, p0: usize) -> &mut ControlFlowManagerImmutableState {
        self.cursor = p0;
        self
    }

    pub(crate) fn forget_subsequent(
        &mut self,
        mutable_state: &mut ControlFlowManagerMutableState,
        p0: usize,
    ) -> &mut ControlFlowManagerImmutableState {
        debug_assert!(p0 >= self.cursor);
        mutable_state.history.truncate(p0);
        self.head = min(self.head, p0);
        self
    }

    pub(crate) fn has_prescribed_future(&self) -> bool {
        self.head > self.cursor
    }
}

pub trait HasControlFlowManagerImmutableState {
    fn get_control_flow_manager_immutable_state(&self) -> ControlFlowManagerImmutableState;
    fn get_control_flow_manager_immutable_state_ref(&self) -> &ControlFlowManagerImmutableState;
    fn get_control_flow_manager_immutable_state_mut(&mut self) -> &mut ControlFlowManagerImmutableState;
}

pub trait HasControlFlowManagerMutableState {
    fn get_control_flow_manager_mutable_state(&self) -> ControlFlowManagerMutableState;
    fn get_control_flow_manager_mutable_state_ref(&self) -> &ControlFlowManagerMutableState;
    fn get_control_flow_manager_mutable_state_mut(&mut self) -> &mut ControlFlowManagerMutableState;
}