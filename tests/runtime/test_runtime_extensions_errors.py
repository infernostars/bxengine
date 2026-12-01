from typing import Any, Sequence

from bxengine.exceptions import BxeRuntimeSyntaxException
from bxengine.parsing.nodes import Node, Nodes
from bxengine.runtime.executor import Executor, ExecutorResult
from bxengine.runtime.extensions.builtin import BuiltinExtension
from bxengine.runtime.extensions.BxeExtension import (
    BxeStatefulExtension,
    BxeStatelessExtension,
    bpp_function,
)
from bxengine.runtime.extensions.discord_stub import BrainGlobalExtension, BrainUserExtension
from bxengine.spans import SpanData

from conftest import run_program, run_program_raw


class MyBxeExtension(BxeStatelessExtension):
    @staticmethod
    @bpp_function()
    def test_basic() -> int:
        return 1

    @staticmethod
    @bpp_function()
    def test_args(val: int) -> int:
        return val * 2

    @staticmethod
    @bpp_function()
    def test_argsfloat(val: float) -> float:
        return val * 2

    @staticmethod
    @bpp_function(node_transformer=True)
    def test_nodetransform(_nodes: list[Node], span: SpanData) -> Node:
        return Nodes.Number("1", span)


class GlobalVariableBppExtension(BxeStatefulExtension):
    def __init__(self):
        self.global_variables: dict[str, Any] = {}

    def post_parse_hook(self, nodes: Sequence[Node]):
        pass

    @bpp_function("GLOBAL")
    def global_fn(self, func_type: str, variable: str, value: Any | None = None) -> Any:
        match func_type.lower():
            case "define":
                self.global_variables[variable] = value
                return ""
            case "var":
                if value is not None:
                    raise BxeRuntimeSyntaxException("GLOBAL VAR expected 2 parameters, but got 3")
                if variable not in self.global_variables:
                    raise NameError(f"No global variable by the name {variable} defined")
                return self.global_variables[variable]
            case _:
                raise BxeRuntimeSyntaxException("GLOBAL needs a function type parameter")


class AliasExtension(BxeStatelessExtension):
    @staticmethod
    @bpp_function(name="ALIASBASE", aliases=["AB", "alias_base"])
    def alias_target() -> str:
        return "alias-ok"


class KeywordOnlyContextExtension(BxeStatelessExtension):
    @staticmethod
    @bpp_function()
    def ctxarg_count(*args, context) -> int:
        context.local_variables["_ctx_seen"] = True
        return len(args)


class TestExtensions:
    def test_executor_registers_builtins_by_default(self):
        assert run_program("[MATH 2 + 3]") == "5"

    def test_stateless_extension(self):
        exts = [BuiltinExtension(), MyBxeExtension()]
        assert run_program("[test_basic]", extensions=exts) == "1"

    def test_stateless_args(self):
        exts = [BuiltinExtension(), MyBxeExtension()]
        assert run_program("[test_args 5]", extensions=exts) == "10"

    def test_stateless_float_coercion(self):
        exts = [BuiltinExtension(), MyBxeExtension()]
        assert run_program("[test_argsfloat 2.5]", extensions=exts) == "5.0"

    def test_stateless_int_to_float_coercion(self):
        exts = [BuiltinExtension(), MyBxeExtension()]
        assert run_program("[test_argsfloat 3]", extensions=exts) == "6.0"

    def test_node_transformer_extension(self):
        exts = [BuiltinExtension(), MyBxeExtension()]
        assert run_program("[test_nodetransform]", extensions=exts) == "1"

    def test_function_alias_primary_name(self):
        exts = [BuiltinExtension(), AliasExtension()]
        assert run_program("[ALIASBASE]", extensions=exts) == "alias-ok"

    def test_function_alias_short_alias(self):
        exts = [BuiltinExtension(), AliasExtension()]
        assert run_program("[AB]", extensions=exts) == "alias-ok"

    def test_function_alias_case_insensitive_alias(self):
        exts = [BuiltinExtension(), AliasExtension()]
        assert run_program("[alias_base]", extensions=exts) == "alias-ok"

    def test_keyword_only_context_injection_with_variadic_args(self):
        exts = [BuiltinExtension(), KeywordOnlyContextExtension()]
        assert run_program("[ctxarg_count a b c]", extensions=exts) == "3"

    def test_global_variable_extension(self):
        assert (
            run_program(
                '[GLOBAL DEFINE x 42] [GLOBAL VAR x]',
                stateful_extensions=[GlobalVariableBppExtension],
            ).strip()
            == "42"
        )

    def test_stateful_isolation_between_executions(self):
        exe = Executor(
            extensions=[BuiltinExtension()],
            stateful_extensions=[GlobalVariableBppExtension],
        )
        from bxengine.tokenizer.tokenize import Tokenizer
        from bxengine.parsing.parser import Parser

        tok1 = Tokenizer.tokenize('[GLOBAL DEFINE x 99]')
        par1 = Parser.parse('[GLOBAL DEFINE x 99]', tok1.tokens)
        r1 = exe.execute(par1.nodes)
        assert isinstance(r1, ExecutorResult.Success)

        tok2 = Tokenizer.tokenize("[GLOBAL VAR x]")
        par2 = Parser.parse("[GLOBAL VAR x]", tok2.tokens)
        r2 = exe.execute(par2.nodes)
        assert isinstance(r2, ExecutorResult.Error)

    def test_stateful_exposed_on_result(self):
        exe = Executor(
            extensions=[BuiltinExtension()],
            stateful_extensions=[GlobalVariableBppExtension],
        )
        from bxengine.tokenizer.tokenize import Tokenizer
        from bxengine.parsing.parser import Parser

        tok = Tokenizer.tokenize('[GLOBAL DEFINE name "Alice"]')
        par = Parser.parse('[GLOBAL DEFINE name "Alice"]', tok.tokens)
        result = exe.execute(par.nodes)
        assert isinstance(result, ExecutorResult.Success)
        gv_exts = [e for e in result.stateful_extensions if isinstance(e, GlobalVariableBppExtension)]
        assert len(gv_exts) == 1
        assert gv_exts[0].global_variables == {"name": "Alice"}


class TestErrors:
    def test_undefined_function(self):
        res = run_program_raw("[NOSUCHFUNC 1]")
        assert isinstance(res, ExecutorResult.Error)
        assert isinstance(res.exception, NameError)

    def test_type_error_propagates(self):
        res = run_program_raw('[ABS "hello"]')
        assert isinstance(res, ExecutorResult.Error)
        assert isinstance(res.exception, ValueError)

    def test_unclosed_bracket(self):
        # BPPCOMPAT: unclosed brackets at EOF are auto-closed by parser
        from bxengine.tokenizer.tokenize import Tokenizer, TokenizationResult
        from bxengine.parsing.parser import Parser, ParsingResult

        tok = Tokenizer.tokenize("[FUNC")
        assert isinstance(tok, TokenizationResult.Success)
        par = Parser.parse("[FUNC", tok.tokens)
        assert isinstance(par, ParsingResult.Success)

    def test_tokenize_unclosed_string_at_top_level(self):
        # Top-level unclosed quotes get absorbed as outer text (BPPCOMPAT)
        from bxengine.tokenizer.tokenize import Tokenizer, TokenizationResult

        res = Tokenizer.tokenize('"unclosed')
        assert isinstance(res, TokenizationResult.Success)

    def test_brain_global_rejects_empty_name_and_falsy_extra_arg(self):
        res_empty = run_program_raw('[GLOBAL DEFINE "" 1]', stateful_extensions=[BrainGlobalExtension])
        assert isinstance(res_empty, ExecutorResult.Error)
        assert isinstance(res_empty.exception, NameError)

        res_extra = run_program_raw(
            '[GLOBAL DEFINE x 1][GLOBAL VAR x 0]',
            stateful_extensions=[BrainGlobalExtension],
        )
        assert isinstance(res_extra, ExecutorResult.Error)
        assert isinstance(res_extra.exception, BxeRuntimeSyntaxException)

    def test_brain_user_rejects_empty_name(self):
        res_empty = run_program_raw('[USER DEFINE "" 1]', stateful_extensions=[BrainUserExtension])
        assert isinstance(res_empty, ExecutorResult.Error)
        assert isinstance(res_empty.exception, NameError)

    def test_log_defaults_to_natural_log(self):
        import math

        out = float(run_program(f"[LOG {math.e}]"))
        assert math.isclose(out, 1.0)

    def test_math_empty_expression_raises_value_error(self):
        res = run_program_raw('[MATH ""]')
        assert isinstance(res, ExecutorResult.Error)
        assert isinstance(res.exception, ValueError)

    def test_index_rejects_non_whole_float(self):
        res = run_program_raw("[INDEX [ARRAY a b c] [MATH 1 + 0.9]]")
        assert isinstance(res, ExecutorResult.Error)
        assert isinstance(res.exception, TypeError)

    def test_try_restores_last_exception_when_fallback_raises(self):
        from bxengine.tokenizer.tokenize import Tokenizer
        from bxengine.parsing.parser import Parser

        exe = Executor()
        session = exe.create_session()
        code = '[TRY [THROW "first"] [THROW "second"]]'
        tok = Tokenizer.tokenize(code)
        par = Parser.parse(code, tok.tokens)
        res = exe.execute_in_session(par.nodes, session)
        assert isinstance(res, ExecutorResult.Error)
        assert session.context.last_exception is None
