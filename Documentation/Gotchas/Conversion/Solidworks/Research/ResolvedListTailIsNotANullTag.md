# A resolved-list footer is not a null object tag

## Expectation

Two zero bytes after a decoded feature can establish a following null object tag.

## Actual behavior

In the four source-bound end-spec and ICE observations, the feature is the last
resolved-list root. The next four bytes are the zero element count of the
part-configuration MBS array. A generic tag parser can interpret the leading
two bytes as null, but the resolved grammar consumes them as a count, not as an
object tag. The complete stream can still close, so completion alone does not
supply the requested following-record witness.

## Workaround

Follow the enclosing typed reader's control flow and require a real subsequent
object read or independently traced boundary. Use a nonterminal feature capture
when the next-record tag is needed. See the [investigation](../../../../Changes/Research/Working/EndSpecIceTypedStopInvestigation.md).
