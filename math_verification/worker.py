"""One verification per process; stdout is a single JSON response."""
import json
import sys

def main():
    # Set limits before importing SymPy. Wall-clock termination is enforced by the parent.
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU,(4,4))
        if sys.platform.startswith('linux'):
            resource.setrlimit(resource.RLIMIT_AS,(512*1024*1024,512*1024*1024))
    except (ImportError,ValueError,OSError):
        pass
    import sympy
    from math_verification.models import MODELS
    from math_verification.engine import run_check
    try:
        payload=json.loads(sys.stdin.buffer.read(16385))
        kind=payload['kind'];spec=MODELS[kind].model_validate(payload['spec'])
        result=run_check(kind,spec)
    except Exception:
        result={'status':'inconclusive','graded':False,'correct':None,
                'message':'Verifier could not complete the check; no grade was assigned.'}
    result['verifier']='sympy';result['verifier_version']=sympy.__version__
    sys.stdout.write(json.dumps(result,allow_nan=False))

if __name__=='__main__':main()
