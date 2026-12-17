# Circle diameter operands differ across readers

A retained P02 circle can have a typed driving-diameter scalar and one decoded
circle while the pinned retained SDK exposes no diameter operand. A newer working
SDK exposed the explicit operand on the same kind of control. Assuming the
operand is always present rejects otherwise measured controls; assuming it exists
when absent invents an ownership relation.

For this bounded training comparison, require one native-verified circle and one
driving diameter, check explicit operands when supplied and record when they are
absent. Independent validation remains necessary before generalizing the binding.
