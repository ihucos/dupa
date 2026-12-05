# Custom Validators in Serializers

A custom validator in a serializer is a user-defined function or class that checks whether incoming data satisfies a rule the framework does not enforce by default, raising a validation error when it does not. In Django REST Framework (DRF), the serializer is the component that converts between complex data types such as model instances and native Python types that can be rendered as JSON or XML, and validation is one of its central responsibilities. Custom validators matter because they let developers express domain rules — a booking date must be in the future, a username must not contain spaces, two fields must be consistent with each other — in a reusable, testable place rather than scattering ad hoc checks through views.

## Context: where validation sits in DRF

DRF is a toolkit for building Web APIs on top of Django, a Python web framework. A serializer class, usually subclassed from `serializers.Serializer` or `serializers.ModelSerializer`, declares fields and defines how data is deserialized (parsed from a request into Python objects) and serialized (converted back for a response). During deserialization the serializer runs a validation pipeline. If any step fails, it raises `serializers.ValidationError`, and the framework typically returns an HTTP 400 response with a structured error body.

Validation in DRF operates at three levels, and custom validators occupy the most reusable of them:

- **Field-level validation**, expressed through `validate_<field_name>` methods or the `validators` argument on a field, checks one field in isolation.
- **Object-level validation**, expressed through a `validate` method on the serializer, checks relationships among multiple fields.
- **Validator callables**, which are standalone functions or classes that can be attached to fields and reused across serializers.

The third category is what "custom validator" most precisely means, though in practice the term is often used loosely to include the other two.

## How the validation pipeline works

When a serializer's `is_valid()` method is called, DRF runs roughly the following sequence. Each field first converts its raw input to a Python type — this is `to_internal_value` — and then runs its own built-in checks, such as type coercion and any validators attached to the field. Field-level `validate_<field_name>` methods run next. Only after all fields pass does the object-level `validate` method run, receiving a dictionary of validated data. If everything succeeds, `validated_data` is populated; otherwise `errors` is populated and `is_valid()` returns `False`.

A custom validator is a callable that receives a single value and returns nothing on success or raises `ValidationError` on failure. The simplest form is a plain function:

```python
from rest_framework import serializers

def is_positive(value):
    if value <= 0:
        raise serializers.ValidationError("Value must be positive.")

class OrderSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(validators=[is_positive])
```

The function is attached to the field through the `validators` argument. Because it is a plain callable, it can be imported and reused by any number of serializers, which is the main advantage over writing the same check inline in several `validate_<field_name>` methods.

## Validator functions versus validator classes

DRF supports both function-based and class-based validators. A function is concise and sufficient for stateless checks. A class is useful when the validator needs configuration, such as a parameter that changes its behaviour, or when it should be reusable with different settings. A class-based validator implements a `__call__` method and typically subclasses `object`; DRF also provides `BaseValidator` and `UniqueValidator` as building blocks.

```python
class MultipleOf:
    def __init__(self, base):
        self.base = base

    def __call__(self, value):
        if value % self.base != 0:
            raise serializers.ValidationError(
                f"Must be a multiple of {self.base}."
            )
```

This validator can then be instantiated with different bases, for example `MultipleOf(5)` or `MultipleOf(10)`. Class-based validators are also convenient when the check needs to be deconstructible, meaning DRF can reproduce the validator's configuration when generating a representation of the serializer — relevant for documentation and for migrations in some workflows.

## Built-in validators and when to write your own

DRF ships with several validators that cover common cases, including `UniqueValidator` (enforces uniqueness across a queryset), `UniqueTogetherValidator` (enforces uniqueness across a combination of fields), `MaxValueValidator`, `MinValueValidator`, `MaxLengthValidator`, `MinLengthValidator`, `RegexValidator`, and `EmailValidator`. These are themselves implemented as callables and are attached automatically to many `ModelSerializer` fields based on the underlying model's constraints.

A custom validator is warranted when the rule is specific to the application's domain and cannot be expressed with these built-ins. Examples include:

- **Cross-field consistency that is not uniqueness**, such as requiring a shipping address only when a physical delivery option is selected. This is usually better handled by the object-level `validate` method, because a single-field validator cannot see other fields.
- **Format rules not covered by a regular expression**, such as checksum validation for an identifier.
- **Business rules involving external state**, such as verifying that a referenced account is active by querying a service. Such validators should be used sparingly because they couple validation to I/O and can make serializers slow or hard to test.
- **Reusable normalisation-plus-check logic** that several serializers share.

A common misconception is that custom validators are the right tool for every rule. In practice, DRF's own documentation recommends field-level `validate_<field_name>` methods for simple per-field checks and the object-level `validate` method for multi-field checks, reserving standalone validator callables for rules that genuinely need to be reused or configured.

## Errors, ordering and interaction with model validation

When a custom validator raises `ValidationError`, DRF collects the message and associates it with the field. Multiple validators on the same field all run, and their errors accumulate, so a field can report several problems at once. Error messages can be plain strings, lists of strings, or dictionaries for nested structures. The `code` argument to `ValidationError` sets a machine-readable identifier such as `"invalid"` or `"required"`, which clients can use to distinguish error types without parsing prose.

Validation ordering matters. Field validators run before the object-level `validate` method, and required-field and type checks run before both. A custom validator therefore receives a value that has already been coerced to the expected Python type, but it should not assume that other fields are present or valid. If a validator depends on a field being valid, the object-level method is the safer place.

DRF validation is distinct from Django model validation. Calling `serializer.is_valid()` does not automatically invoke a model's `full_clean()`, and model-level validators are not always mirrored on serializers. A `ModelSerializer` will pick up many constraints — such as `max_length` and `unique` — but custom model validators registered in `Meta.validators` may need to be reattached to the serializer field explicitly. This gap is a frequent source of confusion: data can pass serializer validation and still fail at the database level, producing an integrity error rather than a clean 400 response.

## Significance, limitations and debate

Custom validators are significant because they centralise domain rules, keep views thin, produce consistent error responses, and are straightforward to unit test in isolation. A validator that takes a value and returns or raises is a pure function in the common case, which makes it easy to reason about and reuse.

Their limitations are equally real. Validators that perform database queries or network calls blur the line between validation and business logic, can cause performance problems, and are harder to test deterministically. Because DRF runs validation synchronously during request handling, a slow validator slows every request that touches the field. Some developers argue that such checks belong in a service layer or in the model, with the serializer validating only shape and format; others counter that keeping all input checks in the serializer gives a single, predictable place to look. There is no universal agreement, and the right choice depends on how much the rule is tied to the API contract versus the domain model.

A further point of debate concerns where uniqueness checks belong. DRF's `UniqueValidator` performs a database query, which is technically I/O inside validation, yet it is a standard and accepted pattern. This shows that the "no I/O in validators" guideline is a heuristic rather than a strict rule, and that consistency and clarity often outweigh purity.
