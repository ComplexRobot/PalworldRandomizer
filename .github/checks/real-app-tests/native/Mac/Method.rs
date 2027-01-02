//! The search for a method of the system, and its change.

use block2::RcBlock;
use objc2::ffi::imp_implementationWithBlock;
use objc2::runtime::{AnyClass, Imp, Method, Sel};
use std::error::Error;

/// The method of the selector. Gives an error when the class has none.
fn Find(class: &AnyClass, selector: Sel) -> Result<&Method, Box<dyn Error>> {
    class
        .instance_method(selector)
        .ok_or_else(|| format!("{class} has no method {selector}.").into())
}

/// What the method of the selector does before `Replace` changes it. Gives an error when the class has no such method.
pub(super) fn ImplementationOf(class: &AnyClass, selector: Sel) -> Result<Imp, Box<dyn Error>> {
    Ok(Find(class, selector)?.implementation())
}

/// Has the method of the selector do nothing but what the block does. The block has to take the object and what the
/// method takes, and to give what the method gives.
pub(super) unsafe fn Replace<Action: ?Sized>(
    class: &AnyClass,
    selector: Sel,
    block: &RcBlock<Action>,
) -> Result<(), Box<dyn Error>> {
    let method = Find(class, selector)?;

    // SAFETY: The caller hands over a block of these types. The system keeps a copy of it.
    unsafe {
        method.set_implementation(imp_implementationWithBlock(RcBlock::as_ptr(block).cast()));
    }

    Ok(())
}