use crate::base_traits::{Combinator, Id};
use std::collections::HashMap;

pub struct Config<Subject, C> {
    pub(crate) subject: Subject,
    pub(crate) symbol_table: HashMap<Id, C>,
}

impl<Subject, C> Config<Subject, C> {
    pub(crate) fn new(string: Subject) -> Self {
        Config { subject: string, symbol_table: HashMap::new() }
    }
}
