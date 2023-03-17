use crate::base_traits::{Combinator, Id};
use std::collections::HashMap;

pub struct Config<Subject, Node, Identifier=Id> {
    pub(crate) subject: Subject,
    pub(crate) symbol_table: HashMap<Identifier, Node>,
    next_id: Identifier,
}

impl<Subject, Node> Config<Subject, Node> {
    pub(crate) fn new(string: Subject) -> Self {
        Config { subject: string, symbol_table: HashMap::new(), next_id: usize::default() }
    }
}

pub trait HasSubject<T> {
    fn get_subject(&self) -> &T;
}

impl<Subject, Node> HasSubject<Subject> for Config<Subject, Node> {
    fn get_subject(&self) -> &Subject {
        &self.subject
    }
}

pub trait ResolveSymbol {
    type T;
    fn resolve_symbol(&self, id: &Id) -> Option<&Self::T>;
}

impl<Subject, Node> ResolveSymbol for Config<Subject, Node> {
    type T = Node;
    fn resolve_symbol(&self, id: &Id) -> Option<&Node> {
        self.symbol_table.get(id)
    }
}

pub trait ModifySymbolTable<T, Id> where Id: Copy {
    fn reserve_id(&mut self) -> Id;
    fn set_symbol(&mut self, id: Id, symbol: T);
    fn add_symbol(&mut self, symbol: T) -> Id {
        let id = self.reserve_id();
        self.set_symbol(id, symbol);
        id
    }
}

impl<Subject, Node> ModifySymbolTable<Node, Id> for Config<Subject, Node, Id> {
    fn reserve_id(&mut self) -> Id {
        let id = self.next_id;
        self.next_id += 1;
        id
    }

    fn set_symbol(&mut self, id: Id, symbol: Node) {
        self.symbol_table.insert(id, symbol);
    }
}


#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Alias {
    pub arg: Id,
}

impl Alias {
    pub fn new(arg: Id) -> Self {
        Alias { arg }
    }
}
